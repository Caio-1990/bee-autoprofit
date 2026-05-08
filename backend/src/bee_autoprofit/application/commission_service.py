"""Comissões de vendedor (Épico S): registo, listagens, performance."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, date, datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from bee_autoprofit.domain.allocation import month_bounds
from bee_autoprofit.domain.commission_payment import CommissionPaymentStatus
from bee_autoprofit.domain.employee_types import EmployeeType
from bee_autoprofit.domain.finance import FinancialEntryType
from bee_autoprofit.domain.sales import ESTORNO_VENDA
from bee_autoprofit.domain.salesperson_commission_calc import (
    calculate_salesperson_commission_amount,
)
from bee_autoprofit.infrastructure.models.commission_entry import CommissionEntry
from bee_autoprofit.infrastructure.models.employee import Employee
from bee_autoprofit.infrastructure.models.financial_entry import FinancialEntry
from bee_autoprofit.infrastructure.models.sale import Sale
from bee_autoprofit.infrastructure.models.salesperson_config import SalespersonConfig
from bee_autoprofit.infrastructure.models.user import User


def _utcnow() -> datetime:
    return datetime.now(UTC)


async def employee_ids_for_user(
    session: AsyncSession,
    *,
    tenant_id: UUID,
    user_id: UUID,
) -> list[UUID]:
    r = await session.execute(
        select(Employee.id).where(
            Employee.tenant_id == tenant_id,
            Employee.user_id == user_id,
        )
    )
    return list(r.scalars().all())


async def create_commission_for_closed_sale(session: AsyncSession, *, sale: Sale) -> None:
    if sale.employee_id is None:
        return
    existing = await session.execute(
        select(CommissionEntry.id).where(CommissionEntry.sale_id == sale.id)
    )
    if existing.scalar_one_or_none() is not None:
        return
    cfg = await session.execute(
        select(SalespersonConfig).where(
            SalespersonConfig.tenant_id == sale.tenant_id,
            SalespersonConfig.employee_id == sale.employee_id,
        )
    )
    row = cfg.scalar_one_or_none()
    if row is None:
        return
    amt = calculate_salesperson_commission_amount(
        sale.total_amount,
        commission_type=row.commission_type,
        commission_rate=row.commission_rate,
        commission_fixed_value=row.commission_fixed_value,
    )
    if amt <= 0:
        return
    ce = CommissionEntry(
        tenant_id=sale.tenant_id,
        sale_id=sale.id,
        salesperson_id=sale.employee_id,
        sale_amount=sale.total_amount,
        commission_type=row.commission_type,
        commission_rate=row.commission_rate,
        commission_fixed_value=row.commission_fixed_value,
        commission_amount=amt,
        payment_status=CommissionPaymentStatus.pending.value,
        paid_at=None,
        notes=None,
    )
    session.add(ce)


async def _total_revenue_and_storno_for_sale(
    session: AsyncSession, *, tenant_id: UUID, sale_id: UUID
) -> tuple[Decimal, Decimal]:
    rev_stmt = select(func.coalesce(func.sum(FinancialEntry.amount), 0)).where(
        FinancialEntry.tenant_id == tenant_id,
        FinancialEntry.sale_id == sale_id,
        FinancialEntry.tipo == FinancialEntryType.receita.value,
        FinancialEntry.category == "receita_venda",
    )
    total_rev = Decimal(str((await session.execute(rev_stmt)).scalar_one()))
    receita_ids = (
        (
            await session.execute(
                select(FinancialEntry.id).where(
                    FinancialEntry.tenant_id == tenant_id,
                    FinancialEntry.sale_id == sale_id,
                    FinancialEntry.tipo == FinancialEntryType.receita.value,
                    FinancialEntry.category == "receita_venda",
                )
            )
        )
        .scalars()
        .all()
    )
    if not receita_ids:
        return total_rev, Decimal("0")
    st_stmt = select(func.coalesce(func.sum(FinancialEntry.amount), 0)).where(
        FinancialEntry.tenant_id == tenant_id,
        FinancialEntry.sale_id == sale_id,
        FinancialEntry.tipo == FinancialEntryType.despesa.value,
        FinancialEntry.category == ESTORNO_VENDA,
        FinancialEntry.counterpart_entry_id.in_(receita_ids),
    )
    total_st = Decimal(str((await session.execute(st_stmt)).scalar_one()))
    return total_rev, total_st


async def sync_cancel_commission_if_sale_fully_storno(
    session: AsyncSession, *, tenant_id: UUID, sale_id: UUID
) -> None:
    ce_r = await session.execute(
        select(CommissionEntry).where(
            CommissionEntry.tenant_id == tenant_id,
            CommissionEntry.sale_id == sale_id,
        )
    )
    ce = ce_r.scalar_one_or_none()
    if ce is None:
        return
    if ce.payment_status != CommissionPaymentStatus.pending.value:
        return
    total_rev, total_st = await _total_revenue_and_storno_for_sale(
        session,
        tenant_id=tenant_id,
        sale_id=sale_id,
    )
    if total_rev <= 0:
        return
    if total_st + Decimal("0.005") < total_rev:
        return
    ce.payment_status = CommissionPaymentStatus.cancelled.value
    ce.paid_at = None


async def list_commission_entries(
    session: AsyncSession,
    *,
    tenant_id: UUID,
    salesperson_id: UUID | None = None,
    payment_status: str | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    scope_salesperson_ids: list[UUID] | None = None,
) -> list[CommissionEntry]:
    stmt = (
        select(CommissionEntry)
        .options(selectinload(CommissionEntry.sale), selectinload(CommissionEntry.salesperson))
        .where(CommissionEntry.tenant_id == tenant_id)
    )
    if scope_salesperson_ids is not None and len(scope_salesperson_ids) == 0:
        return []
    if scope_salesperson_ids is not None:
        stmt = stmt.where(CommissionEntry.salesperson_id.in_(scope_salesperson_ids))
    if salesperson_id is not None:
        stmt = stmt.where(CommissionEntry.salesperson_id == salesperson_id)
    if payment_status is not None:
        stmt = stmt.where(CommissionEntry.payment_status == payment_status)
    if date_from is not None or date_to is not None:
        stmt = stmt.join(Sale, Sale.id == CommissionEntry.sale_id)
        if date_from is not None:
            stmt = stmt.where(Sale.sale_competence_date >= date_from)
        if date_to is not None:
            stmt = stmt.where(Sale.sale_competence_date <= date_to)
    stmt = stmt.order_by(CommissionEntry.created_at.desc())
    r = await session.execute(stmt)
    return list(r.scalars().unique().all())


async def get_commission_entry(
    session: AsyncSession, *, tenant_id: UUID, commission_id: UUID
) -> CommissionEntry | None:
    r = await session.execute(
        select(CommissionEntry)
        .options(selectinload(CommissionEntry.sale), selectinload(CommissionEntry.salesperson))
        .where(CommissionEntry.tenant_id == tenant_id, CommissionEntry.id == commission_id)
    )
    return r.scalar_one_or_none()


@dataclass(frozen=True)
class CommissionSummary:
    total_pending: Decimal
    total_paid: Decimal
    total_cancelled: Decimal
    count_pending: int
    count_paid: int


async def commission_summary(
    session: AsyncSession,
    *,
    tenant_id: UUID,
    month: date | None = None,
    scope_salesperson_ids: list[UUID] | None = None,
) -> CommissionSummary:
    """month: dia no mês desejado (ex.: 1.º); filtra pela competência da venda."""
    stmt = select(
        CommissionEntry.payment_status,
        func.count().label("n"),
        func.coalesce(func.sum(CommissionEntry.commission_amount), 0).label("s"),
    ).where(CommissionEntry.tenant_id == tenant_id)
    if scope_salesperson_ids is not None and len(scope_salesperson_ids) == 0:
        return CommissionSummary(
            total_pending=Decimal("0"),
            total_paid=Decimal("0"),
            total_cancelled=Decimal("0"),
            count_pending=0,
            count_paid=0,
        )
    if scope_salesperson_ids is not None:
        stmt = stmt.where(CommissionEntry.salesperson_id.in_(scope_salesperson_ids))
    if month is not None:
        m0, m1 = month_bounds(month.year, month.month)
        stmt = stmt.join(Sale, Sale.id == CommissionEntry.sale_id).where(
            Sale.sale_competence_date >= m0,
            Sale.sale_competence_date <= m1,
        )
    stmt = stmt.group_by(CommissionEntry.payment_status)
    rows = (await session.execute(stmt)).all()
    pend = paid = canc = Decimal("0")
    cp = ck = 0
    for st, n, s in rows:
        amt = Decimal(str(s))
        if st == CommissionPaymentStatus.pending.value:
            pend += amt
            cp += int(n)
        elif st == CommissionPaymentStatus.paid.value:
            paid += amt
            ck += int(n)
        elif st == CommissionPaymentStatus.cancelled.value:
            canc += amt
    return CommissionSummary(
        total_pending=pend,
        total_paid=paid,
        total_cancelled=canc,
        count_pending=cp,
        count_paid=ck,
    )


async def mark_commission_paid(
    session: AsyncSession, *, tenant_id: UUID, commission_id: UUID
) -> CommissionEntry | None:
    ce = await get_commission_entry(session, tenant_id=tenant_id, commission_id=commission_id)
    if ce is None:
        return None
    if ce.payment_status != CommissionPaymentStatus.pending.value:
        raise ValueError("Só comissões pendentes podem ser marcadas como pagas.")
    ce.payment_status = CommissionPaymentStatus.paid.value
    ce.paid_at = _utcnow()
    return ce


@dataclass(frozen=True)
class SalespersonPerformanceData:
    employee_id: UUID
    employee_name: str
    month: str
    total_sales: Decimal
    sales_count: int
    monthly_target: Decimal | None
    target_percentage: float | None
    total_commissions: Decimal
    commissions_paid: Decimal
    commissions_pending: Decimal


def _month_key(d: date) -> str:
    return f"{d.year:04d}-{d.month:02d}"


async def salesperson_performance_for_month(
    session: AsyncSession,
    *,
    tenant_id: UUID,
    employee_id: UUID,
    year: int,
    month: int,
) -> SalespersonPerformanceData | None:
    emp = await session.get(Employee, employee_id)
    if emp is None or emp.tenant_id != tenant_id:
        return None
    m0, m1 = month_bounds(year, month)
    sales_stmt = select(func.coalesce(func.sum(Sale.total_amount), 0), func.count()).where(
        Sale.tenant_id == tenant_id,
        Sale.employee_id == employee_id,
        Sale.sale_competence_date >= m0,
        Sale.sale_competence_date <= m1,
    )
    total_sales, sales_count = (await session.execute(sales_stmt)).one()
    total_sales = Decimal(str(total_sales))

    cfg_r = await session.execute(
        select(SalespersonConfig).where(
            SalespersonConfig.tenant_id == tenant_id,
            SalespersonConfig.employee_id == employee_id,
        )
    )
    cfg = cfg_r.scalar_one_or_none()
    monthly_target = cfg.monthly_sales_target if cfg else None
    tgt_pct: float | None = None
    if monthly_target is not None and monthly_target > 0:
        tgt_pct = float((total_sales / monthly_target * Decimal(100)).quantize(Decimal("0.01")))

    comm_stmt = select(CommissionEntry).where(
        CommissionEntry.tenant_id == tenant_id,
        CommissionEntry.salesperson_id == employee_id,
    )
    comm_stmt = comm_stmt.join(Sale, Sale.id == CommissionEntry.sale_id).where(
        Sale.sale_competence_date >= m0,
        Sale.sale_competence_date <= m1,
    )
    comm_rows = (await session.execute(comm_stmt)).scalars().all()
    total_comm = Decimal("0")
    paid = Decimal("0")
    pend = Decimal("0")
    for c in comm_rows:
        if c.payment_status == CommissionPaymentStatus.cancelled.value:
            continue
        total_comm += c.commission_amount
        if c.payment_status == CommissionPaymentStatus.paid.value:
            paid += c.commission_amount
        elif c.payment_status == CommissionPaymentStatus.pending.value:
            pend += c.commission_amount

    return SalespersonPerformanceData(
        employee_id=emp.id,
        employee_name=emp.full_name,
        month=_month_key(m0),
        total_sales=total_sales,
        sales_count=int(sales_count),
        monthly_target=monthly_target,
        target_percentage=tgt_pct,
        total_commissions=total_comm,
        commissions_paid=paid,
        commissions_pending=pend,
    )


async def list_salespeople_performance_month(
    session: AsyncSession,
    *,
    tenant_id: UUID,
    year: int,
    month: int,
) -> list[SalespersonPerformanceData]:
    r = await session.execute(
        select(Employee).where(
            Employee.tenant_id == tenant_id,
            Employee.employee_type == EmployeeType.vendedor.value,
            Employee.is_active.is_(True),
        )
    )
    emps = list(r.scalars().all())
    out: list[SalespersonPerformanceData] = []
    for e in emps:
        p = await salesperson_performance_for_month(
            session, tenant_id=tenant_id, employee_id=e.id, year=year, month=month
        )
        if p is not None:
            out.append(p)
    out.sort(key=lambda x: x.total_sales, reverse=True)
    return out


def user_can_view_employee_performance(user: User, *, employee: Employee) -> bool:
    from bee_autoprofit.domain.capabilities import Capability, has_capability

    if has_capability(user, Capability.COMMISSIONS_MANAGE.value):
        return True
    if not has_capability(user, Capability.COMMISSIONS_VIEW.value):
        return False
    return employee.user_id is not None and employee.user_id == user.id
