"""Lançamentos financeiros e relatórios caixa vs competência (Épico E)."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import UTC, date, datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from bee_autoprofit.application import vehicle_cost_service, vehicle_service
from bee_autoprofit.domain.dates import add_calendar_months
from bee_autoprofit.domain.finance import (
    FinanceReportMode,
    FinancialEntryStatus,
    FinancialEntryType,
    FinancialSeriesKind,
    cash_status_settled,
    validate_financial_entry_rules,
)
from bee_autoprofit.domain.vehicle_costs import validate_vehicle_cost_category_binding
from bee_autoprofit.infrastructure.models.financial_entry import FinancialEntry
from bee_autoprofit.infrastructure.models.financial_entry_edit import FinancialEntryEdit
from bee_autoprofit.infrastructure.models.sale import Sale
from bee_autoprofit.infrastructure.models.user import User
from bee_autoprofit.infrastructure.models.cash_register import CashRegister


def _series_uses_installment_rows(*, series_kind: str, has_installment_meta: bool) -> bool:
    """Parcelado é plano; recorrente multi-linha só com metadados de parcela."""
    if series_kind == FinancialSeriesKind.parcelado.value:
        return True
    if series_kind == FinancialSeriesKind.recorrente.value:
        return has_installment_meta
    return False


def _utcnow() -> datetime:
    return datetime.now(UTC)


async def _validate_sale_link(
    session: AsyncSession,
    *,
    user: User,
    sale_id: UUID | None,
    vehicle_id: UUID | None,
) -> None:
    if sale_id is None:
        return
    s = await session.get(Sale, sale_id)
    if s is None or s.tenant_id != user.tenant_id:
        raise ValueError("Venda inválida.")
    if vehicle_id is not None and s.vehicle_id != vehicle_id:
        raise ValueError("Veículo não corresponde à venda.")


async def _validate_counterpart_link(
    session: AsyncSession,
    *,
    user: User,
    counterpart_entry_id: UUID | None,
    sale_id: UUID | None,
) -> None:
    if counterpart_entry_id is None:
        return
    cp = await get_entry_for_user(session, user=user, entry_id=counterpart_entry_id)
    if cp is None:
        raise ValueError("Lançamento de contrapartida inválido.")
    if sale_id is not None and cp.sale_id != sale_id:
        raise ValueError("A contrapartida não pertence à mesma venda.")


async def entry_visible(session: AsyncSession, *, user: User, entry: FinancialEntry) -> bool:
    if entry.tenant_id != user.tenant_id:
        return False
    if entry.vehicle_id is None:
        return True
    v = await vehicle_service.get_vehicle_for_user(session, user=user, vehicle_id=entry.vehicle_id)
    return v is not None


async def get_entry_for_user(
    session: AsyncSession, *, user: User, entry_id: UUID
) -> FinancialEntry | None:
    stmt = (
        select(FinancialEntry)
        .options(selectinload(FinancialEntry.cost_category))
        .where(FinancialEntry.id == entry_id)
    )
    result = await session.execute(stmt)
    row = result.scalar_one_or_none()
    if row is None:
        return None
    if not await entry_visible(session, user=user, entry=row):
        return None
    return row


async def list_entries(
    session: AsyncSession,
    *,
    user: User,
    competence_from: date | None = None,
    competence_to: date | None = None,
    vehicle_id: UUID | None = None,
) -> list[FinancialEntry]:
    q = (
        select(FinancialEntry)
        .options(selectinload(FinancialEntry.cost_category))
        .where(FinancialEntry.tenant_id == user.tenant_id)
    )
    if competence_from is not None:
        q = q.where(FinancialEntry.data_competencia >= competence_from)
    if competence_to is not None:
        q = q.where(FinancialEntry.data_competencia <= competence_to)
    if vehicle_id is not None:
        q = q.where(FinancialEntry.vehicle_id == vehicle_id)
    q = q.order_by(FinancialEntry.data_competencia.desc(), FinancialEntry.id.desc())
    result = await session.execute(q)
    rows = list(result.scalars().all())
    visible: list[FinancialEntry] = []
    for e in rows:
        if await entry_visible(session, user=user, entry=e):
            visible.append(e)
    return visible


async def create_entry(
    session: AsyncSession,
    *,
    user: User,
    data_competencia: date,
    data_pagamento: date | None,
    amount: Decimal,
    tipo: str,
    status: str,
    vehicle_id: UUID | None,
    vehicle_cost_category_id: UUID | None,
    category: str | None,
    description: str | None,
    sale_id: UUID | None = None,
    counterpart_entry_id: UUID | None = None,
    series_kind: str = FinancialSeriesKind.pontual.value,
    parent_entry_id: UUID | None = None,
    installment_index: int | None = None,
    installment_total: int | None = None,
    exclude_from_shop_allocation: bool = False,
    cash_register_id: UUID | None = None,
) -> FinancialEntry:
    if series_kind not in {m.value for m in FinancialSeriesKind}:
        raise ValueError("Tipo de série inválido.")
    has_inst_meta = (
        parent_entry_id is not None
        or installment_index is not None
        or installment_total is not None
    )
    if series_kind == FinancialSeriesKind.pontual.value:
        if has_inst_meta:
            raise ValueError("Lançamento pontual não usa série parcelada.")
    uses_rows = _series_uses_installment_rows(
        series_kind=series_kind,
        has_installment_meta=has_inst_meta,
    )
    if uses_rows:
        if installment_index is None or installment_total is None:
            raise ValueError("Parcelamento exige installment_index e installment_total.")
        if parent_entry_id is None and installment_index != 1:
            raise ValueError("A primeira parcela deve ser índice 1 (cabeça da série).")
        if parent_entry_id is not None and installment_index == 1:
            raise ValueError("Parcela 1 é sempre a cabeça (sem parent_entry_id).")
    elif has_inst_meta:
        raise ValueError(
            "Metadados de parcelas só em série parcelada ou recorrente com plano mensal.",
        )
    if parent_entry_id is not None:
        if not _series_uses_installment_rows(series_kind=series_kind, has_installment_meta=True):
            raise ValueError("Lançamento filho exige série parcelada ou recorrente (plano).")
        parent = await get_entry_for_user(session, user=user, entry_id=parent_entry_id)
        if parent is None:
            raise ValueError("Lançamento pai inválido.")
        if not _series_uses_installment_rows(
            series_kind=parent.series_kind,
            has_installment_meta=True,
        ):
            raise ValueError("O pai deve ser cabeça de parcelamento ou plano recorrente.")
        if parent.series_kind != series_kind:
            raise ValueError("Filho deve ter o mesmo modo de série que o pai.")
        if parent.sale_id != sale_id:
            raise ValueError("Venda (sale_id) da parcela deve coincidir com a do lançamento pai.")

    validate_financial_entry_rules(tipo=tipo, status=status, data_pagamento=data_pagamento)
    validate_vehicle_cost_category_binding(
        tipo=tipo,
        vehicle_id=vehicle_id,
        vehicle_cost_category_id=vehicle_cost_category_id,
        sale_id=sale_id,
    )
    if vehicle_cost_category_id is not None:
        await vehicle_cost_service.resolve_category_for_vehicle_cost(
            session, user=user, category_id=vehicle_cost_category_id
        )
    if vehicle_id is not None:
        v = await vehicle_service.get_vehicle_for_user(session, user=user, vehicle_id=vehicle_id)
        if v is None:
            raise ValueError("Veículo inválido ou fora do âmbito do utilizador.")

    await _validate_sale_link(session, user=user, sale_id=sale_id, vehicle_id=vehicle_id)
    await _validate_counterpart_link(
        session, user=user, counterpart_entry_id=counterpart_entry_id, sale_id=sale_id
    )
    if cash_register_id is not None:
        reg = await session.get(CashRegister, cash_register_id)
        if reg is None or reg.tenant_id != user.tenant_id:
            raise ValueError("Caixa não encontrado.")
        if reg.status != "aberto":
            raise ValueError("Lançamentos só podem ser vinculados a caixa aberto.")

    now = _utcnow()
    row = FinancialEntry(
        tenant_id=user.tenant_id,
        data_competencia=data_competencia,
        data_pagamento=data_pagamento,
        amount=amount,
        tipo=tipo,
        status=status,
        vehicle_id=vehicle_id,
        vehicle_cost_category_id=vehicle_cost_category_id,
        sale_id=sale_id,
        counterpart_entry_id=counterpart_entry_id,
        cash_register_id=cash_register_id,
        series_kind=series_kind,
        parent_entry_id=parent_entry_id,
        installment_index=installment_index,
        installment_total=installment_total,
        exclude_from_shop_allocation=exclude_from_shop_allocation,
        category=category.strip() if category else None,
        description=description,
        created_by_user_id=user.id,
        updated_by_user_id=None,
        created_at=now,
        updated_at=now,
    )
    session.add(row)
    await session.flush()
    await session.refresh(row, attribute_names=["cost_category"])
    return row


async def create_installment_plan(
    session: AsyncSession,
    *,
    user: User,
    data_competencia_inicial: date,
    amount: Decimal,
    tipo: str,
    first_status: str,
    first_data_pagamento: date | None,
    total_installments: int,
    vehicle_id: UUID | None,
    vehicle_cost_category_id: UUID | None,
    category: str | None,
    description: str | None,
    series_kind: str,
    exclude_from_shop_allocation: bool = False,
    cash_register_id: UUID | None = None,
    sale_id: UUID | None = None,
    installment_amounts: Sequence[Decimal] | None = None,
) -> list[FinancialEntry]:
    if series_kind not in (
        FinancialSeriesKind.parcelado.value,
        FinancialSeriesKind.recorrente.value,
    ):
        raise ValueError("Plano mensal só em modo parcelado ou recorrente (contrato).")
    if total_installments < 2 or total_installments > 120:
        raise ValueError("Número de parcelas deve estar entre 2 e 120.")
    if installment_amounts is not None:
        if len(installment_amounts) != total_installments:
            raise ValueError(
                "installment_amounts deve ter o mesmo comprimento que o nº de parcelas.",
            )
        parts_sum = sum(installment_amounts, Decimal("0"))
        if parts_sum != amount:
            raise ValueError(
                "A soma dos montantes das parcelas deve igualar o montante total indicado.",
            )
    out: list[FinancialEntry] = []
    head: FinancialEntry | None = None
    pendente = FinancialEntryStatus.pendente.value
    for i in range(total_installments):
        comp = add_calendar_months(data_competencia_inicial, i)
        base_desc = (description or "").strip()
        suffix = f" ({i + 1}/{total_installments})"
        full_desc = (base_desc + suffix).strip() if base_desc else suffix.strip()
        parent_id = None if i == 0 else (head.id if head is not None else None)
        row_status = first_status if i == 0 else pendente
        row_pay = first_data_pagamento if i == 0 else None
        row_amt = installment_amounts[i] if installment_amounts is not None else amount
        row = await create_entry(
            session,
            user=user,
            data_competencia=comp,
            data_pagamento=row_pay,
            amount=row_amt,
            tipo=tipo,
            status=row_status,
            vehicle_id=vehicle_id,
            vehicle_cost_category_id=vehicle_cost_category_id,
            category=category,
            description=full_desc,
            sale_id=sale_id,
            counterpart_entry_id=None,
            cash_register_id=cash_register_id,
            series_kind=series_kind,
            parent_entry_id=parent_id,
            installment_index=i + 1,
            installment_total=total_installments,
            exclude_from_shop_allocation=exclude_from_shop_allocation,
        )
        if i == 0:
            head = row
        out.append(row)
    return out


async def update_entry(
    session: AsyncSession,
    *,
    user: User,
    entry: FinancialEntry,
    patch: dict,
) -> FinancialEntry:
    if "data_competencia" in patch and patch["data_competencia"] is not None:
        entry.data_competencia = patch["data_competencia"]
    if "data_pagamento" in patch:
        entry.data_pagamento = patch["data_pagamento"]
    if "amount" in patch and patch["amount"] is not None:
        entry.amount = patch["amount"]
    if "tipo" in patch and patch["tipo"] is not None:
        entry.tipo = str(patch["tipo"])
    if "status" in patch and patch["status"] is not None:
        entry.status = str(patch["status"])
    if "category" in patch:
        c = patch["category"]
        entry.category = c.strip() if c else None
    if "description" in patch:
        entry.description = patch["description"]
    if "cash_register_id" in patch:
        crid = patch["cash_register_id"]
        if crid is None:
            entry.cash_register_id = None
        else:
            reg = await session.get(CashRegister, crid)
            if reg is None or reg.tenant_id != user.tenant_id:
                raise ValueError("Caixa não encontrado.")
            if reg.status != "aberto":
                raise ValueError("Só é possível vincular a caixa aberto.")
            entry.cash_register_id = crid
    if "series_kind" in patch and patch["series_kind"] is not None:
        entry.series_kind = str(patch["series_kind"])
    if "installment_index" in patch:
        entry.installment_index = patch["installment_index"]
    if "installment_total" in patch:
        entry.installment_total = patch["installment_total"]

    if "vehicle_id" in patch:
        vid = patch["vehicle_id"]
        if vid is None:
            entry.vehicle_id = None
        else:
            v = await vehicle_service.get_vehicle_for_user(session, user=user, vehicle_id=vid)
            if v is None:
                raise ValueError("Veículo inválido ou fora do âmbito do utilizador.")
            entry.vehicle_id = vid

    if "vehicle_cost_category_id" in patch:
        entry.vehicle_cost_category_id = patch["vehicle_cost_category_id"]
    if "exclude_from_shop_allocation" in patch:
        ev = patch["exclude_from_shop_allocation"]
        if ev is not None:
            entry.exclude_from_shop_allocation = bool(ev)

    validate_financial_entry_rules(
        tipo=entry.tipo,
        status=entry.status,
        data_pagamento=entry.data_pagamento,
    )
    validate_vehicle_cost_category_binding(
        tipo=entry.tipo,
        vehicle_id=entry.vehicle_id,
        vehicle_cost_category_id=entry.vehicle_cost_category_id,
        sale_id=entry.sale_id,
    )
    if entry.vehicle_cost_category_id is not None:
        await vehicle_cost_service.resolve_category_for_vehicle_cost(
            session, user=user, category_id=entry.vehicle_cost_category_id
        )

    if entry.vehicle_id is not None:
        v = await vehicle_service.get_vehicle_for_user(
            session,
            user=user,
            vehicle_id=entry.vehicle_id,
        )
        if v is None:
            raise ValueError("Veículo inválido ou fora do âmbito do utilizador.")

    await _validate_sale_link(
        session,
        user=user,
        sale_id=entry.sale_id,
        vehicle_id=entry.vehicle_id,
    )

    entry.updated_by_user_id = user.id
    entry.updated_at = _utcnow()
    await session.flush()
    await session.refresh(entry, attribute_names=["cost_category"])
    return entry


def _normalize_change_value(value: object) -> object:
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, date):
        return value.isoformat()
    return value


async def edit_entry_with_audit(
    session: AsyncSession,
    *,
    user: User,
    entry: FinancialEntry,
    patch: dict,
    reason: str,
) -> FinancialEntry:
    reason_clean = reason.strip()
    if not reason_clean:
        raise ValueError("Motivo da edição é obrigatório.")

    watched_fields = (
        "description",
        "amount",
        "vehicle_cost_category_id",
        "data_competencia",
    )
    before = {field: getattr(entry, field) for field in watched_fields}
    updated = await update_entry(session, user=user, entry=entry, patch=patch)
    changes: dict[str, dict[str, object | None]] = {}
    for field in watched_fields:
        old = before[field]
        new = getattr(updated, field)
        if old != new:
            changes[field] = {
                "old": _normalize_change_value(old),
                "new": _normalize_change_value(new),
            }
    if not changes:
        raise ValueError("Nenhuma alteração detectada para auditoria.")

    session.add(
        FinancialEntryEdit(
            financial_entry_id=updated.id,
            edited_by_user_id=user.id,
            edited_at=_utcnow(),
            changes_json=changes,
            reason=reason_clean,
            tenant_id=user.tenant_id,
        )
    )
    await session.flush()
    return updated


async def list_edit_history(
    session: AsyncSession,
    *,
    user: User,
    entry_id: UUID,
) -> list[tuple[FinancialEntryEdit, User | None]]:
    stmt = (
        select(FinancialEntryEdit, User)
        .outerjoin(User, User.id == FinancialEntryEdit.edited_by_user_id)
        .where(
            FinancialEntryEdit.tenant_id == user.tenant_id,
            FinancialEntryEdit.financial_entry_id == entry_id,
        )
        .order_by(FinancialEntryEdit.edited_at.desc())
    )
    result = await session.execute(stmt)
    return list(result.all())


async def get_entry_series(
    session: AsyncSession,
    *,
    user: User,
    entry: FinancialEntry,
) -> list[FinancialEntry]:
    root_id = entry.parent_entry_id or entry.id
    stmt = (
        select(FinancialEntry)
        .where(
            FinancialEntry.tenant_id == user.tenant_id,
            (FinancialEntry.id == root_id) | (FinancialEntry.parent_entry_id == root_id),
        )
        .order_by(FinancialEntry.installment_index.asc().nullsfirst(), FinancialEntry.data_competencia.asc())
    )
    result = await session.execute(stmt)
    return list(result.scalars().all())


def get_series_root_id(entry: FinancialEntry) -> UUID:
    return entry.parent_entry_id or entry.id


async def get_series_root_for_entry(
    session: AsyncSession,
    *,
    user: User,
    entry: FinancialEntry,
) -> FinancialEntry:
    root_id = get_series_root_id(entry)
    root = await get_entry_for_user(session, user=user, entry_id=root_id)
    if root is None:
        raise ValueError("Lançamento pai da série não encontrado.")
    return root


def _build_entry_patch_for_series(
    *,
    description: str | None,
    amount: Decimal | None,
    vehicle_id: UUID | None,
    category_id: UUID | None,
    data_competencia: date | None,
    series_kind: str | None,
    installment_index: int,
    installment_total: int,
) -> dict:
    patch: dict[str, object | None] = {}
    if description is not None:
        suffix = f" ({installment_index}/{installment_total})"
        patch["description"] = (description.strip() + suffix).strip() if description.strip() else suffix.strip()
    if amount is not None:
        patch["amount"] = amount
    if vehicle_id is not None:
        patch["vehicle_id"] = vehicle_id
    if category_id is not None:
        patch["vehicle_cost_category_id"] = category_id
    if data_competencia is not None:
        patch["data_competencia"] = data_competencia
    if series_kind is not None:
        patch["series_kind"] = series_kind
    patch["installment_index"] = installment_index
    patch["installment_total"] = installment_total
    return patch


def _current_total_amount(rows: list[FinancialEntry]) -> Decimal:
    total = Decimal("0")
    for row in rows:
        total += row.amount
    return total


def _audit_changes_for_fields(
    *,
    before: FinancialEntry,
    after: FinancialEntry,
    fields: tuple[str, ...],
) -> dict[str, dict[str, object | None]]:
    out: dict[str, dict[str, object | None]] = {}
    for field in fields:
        old = getattr(before, field)
        new = getattr(after, field)
        if old != new:
            out[field] = {"old": _normalize_change_value(old), "new": _normalize_change_value(new)}
    return out


async def preview_series_edit(
    session: AsyncSession,
    *,
    user: User,
    entry: FinancialEntry,
    description: str | None,
    amount: Decimal | None,
    transaction_date: date | None,
    installment_total: int | None,
    series_kind: str | None,
) -> dict:
    root = await get_series_root_for_entry(session, user=user, entry=entry)
    series = await get_entry_series(session, user=user, entry=root)
    current_total = _current_total_amount(series)
    target_total = installment_total if installment_total is not None else (root.installment_total or len(series))
    if target_total < 1:
        target_total = len(series)

    locked = [row for row in series if cash_status_settled(row.status)]
    if target_total < len(series):
        to_delete = series[target_total:]
        locked_to_delete = [row for row in to_delete if cash_status_settled(row.status)]
        if locked_to_delete:
            raise ValueError("Não é permitido reduzir parcelas removendo itens já quitados.")
    else:
        to_delete = []
    to_create_n = max(0, target_total - len(series))
    projected_total = (amount if amount is not None else root.amount) * Decimal(str(target_total))

    updated_ids: list[UUID] = []
    for idx in range(target_total):
        if idx < len(series):
            row = series[idx]
            if cash_status_settled(row.status) and (amount is not None or transaction_date is not None):
                continue
            updated_ids.append(row.id)

    return {
        "root_entry_id": root.id,
        "updated_count": len(updated_ids),
        "created_count": to_create_n,
        "deleted_count": len(to_delete),
        "locked_paid_count": len(locked),
        "current_total_amount": current_total,
        "projected_total_amount": projected_total,
        "updated_entry_ids": updated_ids,
        "created_installments": [len(series) + i + 1 for i in range(to_create_n)],
        "deleted_entry_ids": [row.id for row in to_delete],
    }


async def apply_series_edit(
    session: AsyncSession,
    *,
    user: User,
    entry: FinancialEntry,
    description: str | None,
    amount: Decimal | None,
    vehicle_id: UUID | None,
    category_id: UUID | None,
    transaction_date: date | None,
    installment_total: int | None,
    series_kind: str | None,
    reason: str,
) -> FinancialEntry:
    reason_clean = reason.strip()
    if not reason_clean:
        raise ValueError("Motivo da edição é obrigatório.")
    root = await get_series_root_for_entry(session, user=user, entry=entry)
    series = await get_entry_series(session, user=user, entry=root)
    target_total = installment_total if installment_total is not None else (root.installment_total or len(series))
    if target_total < 1:
        raise ValueError("Número de parcelas inválido.")
    if target_total < len(series):
        for row in series[target_total:]:
            if cash_status_settled(row.status):
                raise ValueError("Não é permitido reduzir série removendo parcelas quitadas.")

    kind = series_kind if series_kind is not None else root.series_kind
    new_amount = amount if amount is not None else root.amount
    base_date = transaction_date if transaction_date is not None else root.data_competencia
    base_desc = description if description is not None else (root.description or "")
    editable_existing = series[: min(len(series), target_total)]

    for idx, row in enumerate(editable_existing, start=1):
        locked = cash_status_settled(row.status)
        patch = _build_entry_patch_for_series(
            description=base_desc,
            amount=None if locked else new_amount,
            vehicle_id=vehicle_id,
            category_id=category_id,
            data_competencia=None if locked else add_calendar_months(base_date, idx - 1),
            series_kind=kind,
            installment_index=idx,
            installment_total=target_total,
        )
        before = FinancialEntry(
            id=row.id,
            tenant_id=row.tenant_id,
            data_competencia=row.data_competencia,
            data_pagamento=row.data_pagamento,
            amount=row.amount,
            tipo=row.tipo,
            status=row.status,
            vehicle_id=row.vehicle_id,
            vehicle_cost_category_id=row.vehicle_cost_category_id,
            sale_id=row.sale_id,
            counterpart_entry_id=row.counterpart_entry_id,
            series_kind=row.series_kind,
            parent_entry_id=row.parent_entry_id,
            installment_index=row.installment_index,
            installment_total=row.installment_total,
            exclude_from_shop_allocation=row.exclude_from_shop_allocation,
            category=row.category,
            description=row.description,
        )
        updated = await update_entry(session, user=user, entry=row, patch=patch)
        changes = _audit_changes_for_fields(
            before=before,
            after=updated,
            fields=(
                "description",
                "amount",
                "vehicle_id",
                "vehicle_cost_category_id",
                "data_competencia",
                "series_kind",
                "installment_index",
                "installment_total",
            ),
        )
        if changes:
            session.add(
                FinancialEntryEdit(
                    financial_entry_id=updated.id,
                    edited_by_user_id=user.id,
                    edited_at=_utcnow(),
                    changes_json=changes,
                    reason=reason_clean,
                    action="edited",
                    tenant_id=user.tenant_id,
                )
            )

    if target_total > len(series):
        for idx in range(len(series) + 1, target_total + 1):
            created = await create_entry(
                session,
                user=user,
                data_competencia=add_calendar_months(base_date, idx - 1),
                data_pagamento=None,
                amount=new_amount,
                tipo=root.tipo,
                status=FinancialEntryStatus.pendente.value,
                vehicle_id=vehicle_id if vehicle_id is not None else root.vehicle_id,
                vehicle_cost_category_id=(
                    category_id if category_id is not None else root.vehicle_cost_category_id
                ),
                category=root.category,
                description=(base_desc.strip() + f" ({idx}/{target_total})").strip(),
                sale_id=root.sale_id,
                counterpart_entry_id=None,
                series_kind=kind,
                parent_entry_id=root.id,
                installment_index=idx,
                installment_total=target_total,
                exclude_from_shop_allocation=root.exclude_from_shop_allocation,
            )
            session.add(
                FinancialEntryEdit(
                    financial_entry_id=created.id,
                    edited_by_user_id=user.id,
                    edited_at=_utcnow(),
                    changes_json={"created": {"old": None, "new": True}},
                    reason=reason_clean,
                    action="edited",
                    tenant_id=user.tenant_id,
                )
            )

    if target_total < len(series):
        rows_to_remove = list(series[target_total:])
        for row in rows_to_remove:
            session.add(
                FinancialEntryEdit(
                    financial_entry_id=row.id,
                    edited_by_user_id=user.id,
                    edited_at=_utcnow(),
                    changes_json={"deleted": {"old": False, "new": True}},
                    reason=reason_clean,
                    action="deleted",
                    tenant_id=user.tenant_id,
                )
            )
        await session.flush()
        for row in rows_to_remove:
            await session.delete(row)
        await session.flush()

    await session.flush()
    await session.refresh(root)
    return root


def entry_can_delete(entry: FinancialEntry) -> bool:
    return not cash_status_settled(entry.status)


async def delete_entry_with_audit(
    session: AsyncSession,
    *,
    user: User,
    entry: FinancialEntry,
    reason: str,
) -> None:
    reason_clean = reason.strip()
    if not reason_clean:
        raise ValueError("Motivo da exclusão é obrigatório.")
    if not entry_can_delete(entry):
        raise ValueError("Não é permitido excluir parcela já paga/conciliada.")

    session.add(
        FinancialEntryEdit(
            financial_entry_id=entry.id,
            edited_by_user_id=user.id,
            edited_at=_utcnow(),
            changes_json={
                "status": {"old": entry.status, "new": None},
                "deleted": {"old": False, "new": True},
            },
            reason=reason_clean,
            action="deleted",
            tenant_id=user.tenant_id,
        )
    )
    await session.flush()
    await session.delete(entry)
    await session.flush()


async def delete_entry(session: AsyncSession, *, entry: FinancialEntry) -> None:
    await session.delete(entry)


async def report_summary(
    session: AsyncSession,
    *,
    user: User,
    mode: FinanceReportMode,
    date_from: date,
    date_to: date,
) -> tuple[FinanceReportMode, date, date, Decimal, Decimal, Decimal, int]:
    if date_from > date_to:
        raise ValueError("Intervalo de datas inválido.")

    q = select(FinancialEntry).where(FinancialEntry.tenant_id == user.tenant_id)
    if mode == FinanceReportMode.caixa:
        q = q.where(
            and_(
                FinancialEntry.data_pagamento.is_not(None),
                FinancialEntry.data_pagamento >= date_from,
                FinancialEntry.data_pagamento <= date_to,
            )
        )
    else:
        q = q.where(
            and_(
                FinancialEntry.data_competencia >= date_from,
                FinancialEntry.data_competencia <= date_to,
            )
        )

    result = await session.execute(q)
    rows = list(result.scalars().all())

    total_rec = Decimal("0")
    total_desp = Decimal("0")
    count = 0
    for e in rows:
        if not await entry_visible(session, user=user, entry=e):
            continue
        count += 1
        if e.tipo == FinancialEntryType.receita.value:
            total_rec += e.amount
        else:
            total_desp += e.amount

    saldo = total_rec - total_desp
    return mode, date_from, date_to, total_rec, total_desp, saldo, count
