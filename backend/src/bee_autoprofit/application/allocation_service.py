"""Rateio mensal de custos da loja (Épico G2)."""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import ROUND_DOWN, Decimal
from uuid import UUID

from sqlalchemy import and_, delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from bee_autoprofit.application import vehicle_service
from bee_autoprofit.domain.allocation import eligible_days_in_month, month_bounds
from bee_autoprofit.domain.finance import FinancialEntryType
from bee_autoprofit.infrastructure.models.allocation_line import AllocationLine
from bee_autoprofit.infrastructure.models.allocation_run import AllocationRun
from bee_autoprofit.infrastructure.models.financial_entry import FinancialEntry
from bee_autoprofit.infrastructure.models.user import User
from bee_autoprofit.infrastructure.models.vehicle import Vehicle


def _utcnow() -> datetime:
    return datetime.now(UTC)


async def sum_shop_costs_for_month(
    session: AsyncSession, *, tenant_id: UUID, year: int, month: int
) -> Decimal:
    """Despesas da loja (sem veículo) com competência no mês civil."""
    start_d, end_d = month_bounds(year, month)
    stmt = select(func.coalesce(func.sum(FinancialEntry.amount), 0)).where(
        and_(
            FinancialEntry.tenant_id == tenant_id,
            FinancialEntry.tipo == FinancialEntryType.despesa.value,
            FinancialEntry.vehicle_id.is_(None),
            FinancialEntry.exclude_from_shop_allocation.is_(False),
            FinancialEntry.data_competencia >= start_d,
            FinancialEntry.data_competencia <= end_d,
        )
    )
    raw = (await session.execute(stmt)).scalar_one()
    return Decimal(raw)


async def get_run(
    session: AsyncSession, *, user: User, year: int, month: int
) -> AllocationRun | None:
    stmt = (
        select(AllocationRun)
        .options(selectinload(AllocationRun.lines))
        .where(
            and_(
                AllocationRun.tenant_id == user.tenant_id,
                AllocationRun.calendar_year == year,
                AllocationRun.calendar_month == month,
            )
        )
    )
    return (await session.execute(stmt)).scalar_one_or_none()


async def run_monthly_allocation(
    session: AsyncSession,
    *,
    user: User,
    year: int,
    month: int,
) -> AllocationRun:
    if month < 1 or month > 12:
        raise ValueError("Mês inválido.")
    if year < 2000 or year > 2100:
        raise ValueError("Ano inválido.")

    await session.execute(
        delete(AllocationRun).where(
            and_(
                AllocationRun.tenant_id == user.tenant_id,
                AllocationRun.calendar_year == year,
                AllocationRun.calendar_month == month,
            )
        )
    )
    await session.flush()

    total_shop = await sum_shop_costs_for_month(
        session,
        tenant_id=user.tenant_id,
        year=year,
        month=month,
    )

    v_result = await session.execute(select(Vehicle).where(Vehicle.tenant_id == user.tenant_id))
    vehicles = list(v_result.scalars().all())
    vids = [v.id for v in vehicles]
    tmap = await vehicle_service.load_transitions_by_vehicle_ids(session, vehicle_ids=vids)

    days_by_vehicle: dict[UUID, int] = {}
    for v in vehicles:
        days_by_vehicle[v.id] = eligible_days_in_month(
            stock_start_at=v.stock_start_at,
            transitions_asc=tmap.get(v.id, []),
            year=year,
            month=month,
        )

    total_eligible_days = sum(days_by_vehicle.values())

    run = AllocationRun(
        tenant_id=user.tenant_id,
        calendar_year=year,
        calendar_month=month,
        total_shop_costs=total_shop,
        total_eligible_vehicle_days=total_eligible_days,
        created_at=_utcnow(),
        created_by_user_id=user.id,
    )
    session.add(run)
    await session.flush()

    if total_eligible_days <= 0 or total_shop <= 0:
        await session.refresh(run, attribute_names=["lines"])
        return run

    items = [(vid, d) for vid, d in days_by_vehicle.items() if d > 0]
    items.sort(key=lambda x: str(x[0]))
    total_days_dec = Decimal(total_eligible_days)
    acc = Decimal("0")
    for i, (vid, ed) in enumerate(items):
        share = Decimal(ed) / total_days_dec
        if i == len(items) - 1:
            amt = total_shop - acc
        else:
            amt = (total_shop * share).quantize(Decimal("0.01"), rounding=ROUND_DOWN)
            acc += amt
        line = AllocationLine(
            tenant_id=user.tenant_id,
            allocation_run_id=run.id,
            vehicle_id=vid,
            eligible_days=ed,
            day_share=share,
            allocated_amount=amt,
        )
        session.add(line)

    await session.flush()
    await session.refresh(run, attribute_names=["lines"])
    return run
