"""Vendas (H1), comissão na venda (H2) e estorno financeiro (H3)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, date, datetime
from decimal import ROUND_HALF_UP, Decimal
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from bee_autoprofit.application import (
    commission_service,
    employee_service,
    finance_service,
    tenant_sales_settings_service,
    vehicle_cmv_service,
    vehicle_service,
)
from bee_autoprofit.domain.allocation import month_bounds
from bee_autoprofit.domain.finance import (
    FinancialEntryStatus,
    FinancialEntryType,
    FinancialSeriesKind,
)
from bee_autoprofit.domain.sales import (
    COMISSAO_PCT_LUCRO,
    COMISSAO_PCT_VENDA,
    ESTORNO_VENDA,
    split_sale_total_into_installments,
)
from bee_autoprofit.domain.vehicle_state import VehicleState
from bee_autoprofit.infrastructure.models.financial_entry import FinancialEntry
from bee_autoprofit.infrastructure.models.sale import Sale
from bee_autoprofit.infrastructure.models.user import User
from bee_autoprofit.infrastructure.models.vehicle import Vehicle


def _utcnow() -> datetime:
    return datetime.now(UTC)


@dataclass(frozen=True)
class CloseSaleResult:
    sale: Sale
    vehicle: Vehicle
    financial_entry_ids: list[UUID]


async def get_sale(session: AsyncSession, *, user: User, sale_id: UUID) -> Sale | None:
    s = await session.get(Sale, sale_id)
    if s is None or s.tenant_id != user.tenant_id:
        return None
    v = await vehicle_service.get_vehicle_for_user(session, user=user, vehicle_id=s.vehicle_id)
    if v is None:
        return None
    return s


async def get_sale_for_vehicle(
    session: AsyncSession, *, user: User, vehicle_id: UUID
) -> Sale | None:
    r = await session.execute(
        select(Sale).where(
            Sale.tenant_id == user.tenant_id,
            Sale.vehicle_id == vehicle_id,
        )
    )
    s = r.scalar_one_or_none()
    if s is None:
        return None
    v = await vehicle_service.get_vehicle_for_user(session, user=user, vehicle_id=vehicle_id)
    if v is None:
        return None
    return s


async def sum_storno_for_counterpart(
    session: AsyncSession, *, tenant_id: UUID, counterpart_entry_id: UUID
) -> Decimal:
    stmt = select(func.coalesce(func.sum(FinancialEntry.amount), 0)).where(
        FinancialEntry.tenant_id == tenant_id,
        FinancialEntry.counterpart_entry_id == counterpart_entry_id,
        FinancialEntry.category == ESTORNO_VENDA,
    )
    return Decimal((await session.execute(stmt)).scalar_one())


async def close_sale(
    session: AsyncSession,
    *,
    user: User,
    vehicle_id: UUID,
    sale_competence_date: date,
    total_amount: Decimal,
    data_pagamento: date | None,
    revenue_status: str,
    notes: str | None,
    seller_user_id: UUID | None,
    revenue_installments: int | None = None,
    seller_employee_id: UUID | None = None,
) -> CloseSaleResult:
    v = await vehicle_service.get_vehicle_for_user(session, user=user, vehicle_id=vehicle_id)
    if v is None:
        raise ValueError("Veículo não encontrado.")
    if v.state != VehicleState.disponivel.value:
        raise ValueError("Só é possível vender veículos em estado disponível.")

    cmv = await vehicle_cmv_service.vehicle_cmv_summary(session, user=user, vehicle_id=vehicle_id)
    if cmv is None:
        raise ValueError("Não foi possível calcular o CMV para a comissão sobre lucro.")
    profit_base = total_amount - cmv.cmv_total
    if profit_base < 0:
        profit_base = Decimal("0")

    seller_user_id_final = seller_user_id
    employee_id_final: UUID | None = None

    if seller_employee_id is not None:
        emp = await employee_service.get_active_salesperson(
            session, tenant_id=user.tenant_id, employee_id=seller_employee_id
        )
        if emp is None:
            raise ValueError("Funcionário vendedor inválido, inactivo ou não é vendedor.")
        employee_id_final = emp.id
        if seller_user_id_final is None and emp.user_id is not None:
            seller_user_id_final = emp.user_id

    if seller_user_id_final is not None:
        su = await session.get(User, seller_user_id_final)
        if su is None or su.tenant_id != user.tenant_id:
            raise ValueError("Vendedor inválido para esta loja.")
    else:
        seller_user_id_final = user.id

    reason = (notes or "").strip() or "Venda registada"
    v = await vehicle_service.transition_vehicle(
        session,
        user=user,
        vehicle=v,
        to_state=VehicleState.vendido.value,
        reason=reason[:4000],
    )

    now = _utcnow()
    sale = Sale(
        tenant_id=user.tenant_id,
        vehicle_id=vehicle_id,
        sale_competence_date=sale_competence_date,
        total_amount=total_amount,
        seller_user_id=seller_user_id_final,
        employee_id=employee_id_final,
        notes=notes,
        created_by_user_id=user.id,
        created_at=now,
    )
    session.add(sale)
    await session.flush()

    entry_ids: list[UUID] = []

    if revenue_installments is not None and revenue_installments >= 2:
        parts = split_sale_total_into_installments(total_amount, revenue_installments)
        rev_rows = await finance_service.create_installment_plan(
            session,
            user=user,
            data_competencia_inicial=sale_competence_date,
            amount=total_amount,
            tipo=FinancialEntryType.receita.value,
            first_status=revenue_status,
            first_data_pagamento=data_pagamento,
            total_installments=revenue_installments,
            vehicle_id=vehicle_id,
            vehicle_cost_category_id=None,
            category="receita_venda",
            description=f"Receita de venda (sale_id={sale.id})",
            series_kind=FinancialSeriesKind.parcelado.value,
            exclude_from_shop_allocation=False,
            sale_id=sale.id,
            installment_amounts=parts,
        )
        entry_ids.extend(r.id for r in rev_rows)
    else:
        rev = await finance_service.create_entry(
            session,
            user=user,
            data_competencia=sale_competence_date,
            data_pagamento=data_pagamento,
            amount=total_amount,
            tipo=FinancialEntryType.receita.value,
            status=revenue_status,
            vehicle_id=vehicle_id,
            vehicle_cost_category_id=None,
            category="receita_venda",
            description=f"Receita de venda (sale_id={sale.id})",
            sale_id=sale.id,
            counterpart_entry_id=None,
        )
        entry_ids.append(rev.id)

    settings = await tenant_sales_settings_service.get_settings(session, tenant_id=user.tenant_id)
    if revenue_status == FinancialEntryStatus.recebido.value:
        com_status = FinancialEntryStatus.pago.value
        com_pay = data_pagamento
    else:
        com_status = FinancialEntryStatus.pendente.value
        com_pay = None

    if settings is not None and settings.commission_sale_percent is not None:
        pct = settings.commission_sale_percent
        if pct > 0:
            amt = (total_amount * pct / Decimal(100)).quantize(
                Decimal("0.01"),
                rounding=ROUND_HALF_UP,
            )
            if amt > 0:
                ce = await finance_service.create_entry(
                    session,
                    user=user,
                    data_competencia=sale_competence_date,
                    data_pagamento=com_pay,
                    amount=amt,
                    tipo=FinancialEntryType.despesa.value,
                    status=com_status,
                    vehicle_id=vehicle_id,
                    vehicle_cost_category_id=None,
                    category=COMISSAO_PCT_VENDA,
                    description="Comissão percentual sobre valor de venda",
                    sale_id=sale.id,
                    counterpart_entry_id=None,
                )
                entry_ids.append(ce.id)

    if settings is not None and settings.commission_profit_percent is not None:
        pct = settings.commission_profit_percent
        if pct > 0 and profit_base > 0:
            amt = (profit_base * pct / Decimal(100)).quantize(
                Decimal("0.01"),
                rounding=ROUND_HALF_UP,
            )
            if amt > 0:
                ce = await finance_service.create_entry(
                    session,
                    user=user,
                    data_competencia=sale_competence_date,
                    data_pagamento=com_pay,
                    amount=amt,
                    tipo=FinancialEntryType.despesa.value,
                    status=com_status,
                    vehicle_id=vehicle_id,
                    vehicle_cost_category_id=None,
                    category=COMISSAO_PCT_LUCRO,
                    description="Comissão percentual sobre lucro bruto estimado (venda − CMV)",
                    sale_id=sale.id,
                    counterpart_entry_id=None,
                )
                entry_ids.append(ce.id)

    await commission_service.create_commission_for_closed_sale(session, sale=sale)

    return CloseSaleResult(sale=sale, vehicle=v, financial_entry_ids=entry_ids)


async def create_storno_entry(
    session: AsyncSession,
    *,
    user: User,
    sale_id: UUID,
    counterpart_entry_id: UUID,
    amount: Decimal,
    data_competencia: date,
    data_pagamento: date | None,
    status: str,
    description: str | None,
) -> FinancialEntry:
    sale = await get_sale(session, user=user, sale_id=sale_id)
    if sale is None:
        raise ValueError("Venda não encontrada.")

    cp = await finance_service.get_entry_for_user(session, user=user, entry_id=counterpart_entry_id)
    if cp is None:
        raise ValueError("Lançamento de receita não encontrado.")
    if cp.sale_id != sale_id:
        raise ValueError("A receita não pertence a esta venda.")
    if cp.tipo != FinancialEntryType.receita.value:
        raise ValueError("Apenas receitas podem ser estornadas desta forma.")

    already = await sum_storno_for_counterpart(
        session,
        tenant_id=user.tenant_id,
        counterpart_entry_id=cp.id,
    )
    remaining = cp.amount - already
    if amount > remaining:
        raise ValueError("Montante de estorno superior ao saldo disponível nesta receita.")

    entry = await finance_service.create_entry(
        session,
        user=user,
        data_competencia=data_competencia,
        data_pagamento=data_pagamento,
        amount=amount,
        tipo=FinancialEntryType.despesa.value,
        status=status,
        vehicle_id=cp.vehicle_id,
        vehicle_cost_category_id=None,
        category=ESTORNO_VENDA,
        description=description or "Estorno / devolução financeira vinculada à receita de venda",
        sale_id=sale_id,
        counterpart_entry_id=counterpart_entry_id,
    )
    await commission_service.sync_cancel_commission_if_sale_fully_storno(
        session, tenant_id=user.tenant_id, sale_id=sale_id
    )
    return entry


async def load_sale_financial_entries(
    session: AsyncSession,
    *,
    tenant_id: UUID,
    sale_id: UUID,
) -> list[FinancialEntry]:
    r = await session.execute(
        select(FinancialEntry)
        .where(FinancialEntry.tenant_id == tenant_id, FinancialEntry.sale_id == sale_id)
        .order_by(FinancialEntry.created_at.asc())
    )
    return list(r.scalars().all())


async def sales_metrics(
    session: AsyncSession,
    *,
    user: User,
    year: int,
    month: int,
) -> tuple[int, Decimal, Decimal, Decimal | None, Decimal | None]:
    """Nº vendas no mês, soma valores de venda, comissões no mês, metas configuradas."""
    m0, m1 = month_bounds(year, month)
    sales_rows = (
        (
            await session.execute(
                select(Sale).where(
                    Sale.tenant_id == user.tenant_id,
                    Sale.sale_competence_date >= m0,
                    Sale.sale_competence_date <= m1,
                )
            )
        )
        .scalars()
        .all()
    )
    n = len(sales_rows)
    total_sales = sum((s.total_amount for s in sales_rows), Decimal("0"))

    com_stmt = select(func.coalesce(func.sum(FinancialEntry.amount), 0)).where(
        FinancialEntry.tenant_id == user.tenant_id,
        FinancialEntry.tipo == FinancialEntryType.despesa.value,
        FinancialEntry.data_competencia >= m0,
        FinancialEntry.data_competencia <= m1,
        FinancialEntry.category.in_((COMISSAO_PCT_VENDA, COMISSAO_PCT_LUCRO)),
    )
    total_commission = Decimal((await session.execute(com_stmt)).scalar_one())

    st = await tenant_sales_settings_service.get_settings(session, tenant_id=user.tenant_id)
    grev = st.goal_monthly_revenue if st else None
    gprof = st.goal_monthly_profit if st else None
    return n, total_sales, total_commission, grev, gprof
