"""Relatórios (Épico S): performance de vendas."""

from __future__ import annotations

from datetime import date
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from bee_autoprofit.api.deps import get_db_with_tenant, require_capability
from bee_autoprofit.api.routes.commissions import _parse_month
from bee_autoprofit.api.schemas.commission import (
    CommissionEntryOut,
    SalespersonPerformanceOut,
    commission_entry_to_out,
)
from bee_autoprofit.application import commission_service
from bee_autoprofit.domain.capabilities import Capability
from bee_autoprofit.infrastructure.models.user import User

router = APIRouter(prefix="/reports", tags=["reports"])


@router.get("/commissions", response_model=list[CommissionEntryOut])
async def reports_commissions_route(
    session: Annotated[AsyncSession, Depends(get_db_with_tenant)],
    current: Annotated[User, Depends(require_capability(Capability.REPORTS_VIEW.value))],
    salesperson_id: Annotated[UUID | None, Query()] = None,
    payment_status: Annotated[str | None, Query()] = None,
    date_from: Annotated[date | None, Query()] = None,
    date_to: Annotated[date | None, Query()] = None,
) -> list[CommissionEntryOut]:
    """Mesmo conjunto que GET /commissions, sem âmbito de vendedor (visão gestão)."""
    sp = salesperson_id
    rows = await commission_service.list_commission_entries(
        session,
        tenant_id=current.tenant_id,
        salesperson_id=sp,
        payment_status=payment_status,
        date_from=date_from,
        date_to=date_to,
        scope_salesperson_ids=None,
    )
    return [commission_entry_to_out(r) for r in rows]


@router.get("/sales-performance", response_model=list[SalespersonPerformanceOut])
async def sales_performance_route(
    session: Annotated[AsyncSession, Depends(get_db_with_tenant)],
    current: Annotated[User, Depends(require_capability(Capability.REPORTS_VIEW.value))],
    month: Annotated[str | None, Query()] = None,
) -> list[SalespersonPerformanceOut]:
    m = _parse_month(month)
    rows = await commission_service.list_salespeople_performance_month(
        session, tenant_id=current.tenant_id, year=m.year, month=m.month
    )
    return [
        SalespersonPerformanceOut(
            employee_id=r.employee_id,
            employee_name=r.employee_name,
            month=r.month,
            total_sales=r.total_sales,
            sales_count=r.sales_count,
            monthly_target=r.monthly_target,
            target_percentage=r.target_percentage,
            total_commissions=r.total_commissions,
            commissions_paid=r.commissions_paid,
            commissions_pending=r.commissions_pending,
        )
        for r in rows
    ]
