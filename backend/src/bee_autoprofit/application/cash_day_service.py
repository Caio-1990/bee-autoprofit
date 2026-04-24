"""Sessão de caixa diária e totais por data de pagamento (movimento efetivo)."""

from __future__ import annotations

from datetime import UTC, date, datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from bee_autoprofit.application import vehicle_service
from bee_autoprofit.domain.finance import FinancialEntryType, cash_status_settled
from bee_autoprofit.infrastructure.models.daily_cash_session import DailyCashSession
from bee_autoprofit.infrastructure.models.financial_entry import FinancialEntry
from bee_autoprofit.infrastructure.models.user import User


def _utcnow() -> datetime:
    return datetime.now(UTC)


class CashDayMovementTotals:
    __slots__ = ("total_entradas", "total_saidas", "saldo_movimento", "num_lancamentos")

    def __init__(
        self,
        *,
        total_entradas: Decimal,
        total_saidas: Decimal,
        saldo_movimento: Decimal,
        num_lancamentos: int,
    ) -> None:
        self.total_entradas = total_entradas
        self.total_saidas = total_saidas
        self.saldo_movimento = saldo_movimento
        self.num_lancamentos = num_lancamentos


async def _entry_visible(session: AsyncSession, *, user: User, entry: FinancialEntry) -> bool:
    if entry.tenant_id != user.tenant_id:
        return False
    if entry.vehicle_id is None:
        return True
    v = await vehicle_service.get_vehicle_for_user(session, user=user, vehicle_id=entry.vehicle_id)
    return v is not None


async def movement_totals_for_cash_day(
    session: AsyncSession,
    *,
    user: User,
    business_date: date,
) -> CashDayMovementTotals:
    """Soma lançamentos quitados cuja data_pagamento é o dia (fluxo de caixa do dia)."""
    stmt = select(FinancialEntry).where(
        and_(
            FinancialEntry.tenant_id == user.tenant_id,
            FinancialEntry.data_pagamento == business_date,
        )
    )
    rows = list((await session.execute(stmt)).scalars().all())
    entradas = Decimal("0")
    saidas = Decimal("0")
    n = 0
    for e in rows:
        if not cash_status_settled(e.status):
            continue
        if not await _entry_visible(session, user=user, entry=e):
            continue
        n += 1
        if e.tipo == FinancialEntryType.receita.value:
            entradas += e.amount
        else:
            saidas += e.amount
    saldo = entradas - saidas
    return CashDayMovementTotals(
        total_entradas=entradas,
        total_saidas=saidas,
        saldo_movimento=saldo,
        num_lancamentos=n,
    )


async def get_session_for_date(
    session: AsyncSession,
    *,
    user: User,
    business_date: date,
) -> DailyCashSession | None:
    stmt = select(DailyCashSession).where(
        DailyCashSession.tenant_id == user.tenant_id,
        DailyCashSession.business_date == business_date,
    )
    return (await session.execute(stmt)).scalar_one_or_none()


async def open_session(
    session: AsyncSession,
    *,
    user: User,
    business_date: date,
    opening_balance: Decimal,
    notes_open: str | None,
) -> DailyCashSession:
    existing = await get_session_for_date(session, user=user, business_date=business_date)
    if existing is not None:
        if existing.status == "fechado":
            raise ValueError("Este dia já tem sessão de caixa fechada.")
        raise ValueError("Sessão de caixa já aberta para esta data.")
    row = DailyCashSession(
        tenant_id=user.tenant_id,
        business_date=business_date,
        opening_balance=opening_balance,
        status="aberto",
        notes_open=(notes_open.strip() if notes_open else None),
        opened_at=_utcnow(),
        opened_by_user_id=user.id,
    )
    session.add(row)
    await session.flush()
    await session.refresh(row)
    return row


async def close_session(
    session: AsyncSession,
    *,
    user: User,
    session_id: UUID,
    closing_balance: Decimal,
    notes_close: str | None,
) -> DailyCashSession:
    row = await session.get(DailyCashSession, session_id)
    if row is None or row.tenant_id != user.tenant_id:
        raise ValueError("Sessão não encontrada.")
    if row.status != "aberto":
        raise ValueError("Sessão já fechada.")
    row.closing_balance = closing_balance
    row.status = "fechado"
    row.notes_close = notes_close.strip() if notes_close else None
    row.closed_at = _utcnow()
    row.closed_by_user_id = user.id
    await session.flush()
    await session.refresh(row)
    return row


async def expected_cash_from_movement(
    session: AsyncSession,
    *,
    user: User,
    business_date: date,
    opening_balance: Decimal,
) -> Decimal:
    """Saldo esperado no fecho: abertura + entradas − saídas (só movimento do dia)."""
    m = await movement_totals_for_cash_day(session, user=user, business_date=business_date)
    return (opening_balance + m.saldo_movimento).quantize(Decimal("0.01"))


async def list_entries_for_cash_day(
    session: AsyncSession,
    *,
    user: User,
    business_date: date,
) -> list[FinancialEntry]:
    """Lançamentos quitados com data_pagamento neste dia (mesmo critério do movimento de caixa)."""
    stmt = (
        select(FinancialEntry)
        .options(selectinload(FinancialEntry.cost_category))
        .where(
            and_(
                FinancialEntry.tenant_id == user.tenant_id,
                FinancialEntry.data_pagamento == business_date,
            )
        )
        .order_by(FinancialEntry.tipo.asc(), FinancialEntry.amount.desc(), FinancialEntry.id.asc())
    )
    rows = list((await session.execute(stmt)).scalars().all())
    out: list[FinancialEntry] = []
    for e in rows:
        if not cash_status_settled(e.status):
            continue
        if await _entry_visible(session, user=user, entry=e):
            out.append(e)
    return out


async def list_sessions(
    session: AsyncSession,
    *,
    user: User,
    limit: int = 30,
) -> list[DailyCashSession]:
    """Últimas sessões de caixa da loja (por data de negócio, mais recentes primeiro)."""
    lim = max(1, min(limit, 100))
    stmt = (
        select(DailyCashSession)
        .where(DailyCashSession.tenant_id == user.tenant_id)
        .order_by(DailyCashSession.business_date.desc(), DailyCashSession.opened_at.desc())
        .limit(lim)
    )
    return list((await session.execute(stmt)).scalars().all())


async def build_cash_day_detail(
    session: AsyncSession,
    *,
    user: User,
    business_date: date,
) -> tuple[DailyCashSession | None, CashDayMovementTotals, Decimal, Decimal | None]:
    """Devolve sessão (se existir), totais de movimento, saldo esperado e diferença (se fechado)."""
    sess = await get_session_for_date(session, user=user, business_date=business_date)
    mov = await movement_totals_for_cash_day(session, user=user, business_date=business_date)
    opening = sess.opening_balance if sess is not None else Decimal("0")
    esperado = (opening + mov.saldo_movimento).quantize(Decimal("0.01"))
    diff: Decimal | None = None
    if sess is not None and sess.status == "fechado" and sess.closing_balance is not None:
        diff = (sess.closing_balance - esperado).quantize(Decimal("0.01"))
    return sess, mov, esperado, diff
