"""Épico S — listagem e gestão de comissões de vendedor."""

from __future__ import annotations

from datetime import date
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from bee_autoprofit.api.deps import get_db_with_tenant, require_capability
from bee_autoprofit.api.schemas.commission import (
    CommissionEntryOut,
    CommissionSummaryOut,
    commission_entry_to_out,
)
from bee_autoprofit.application import commission_service
from bee_autoprofit.domain.capabilities import Capability, has_capability
from bee_autoprofit.infrastructure.models.user import User

router = APIRouter(prefix="/commissions", tags=["commissions"])


def _parse_month(s: str | None) -> date:
    if not s or not str(s).strip():
        t = date.today()
        return date(t.year, t.month, 1)
    parts = str(s).strip().split("-")
    if len(parts) != 2:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="month deve ser YYYY-MM",
        )
    try:
        y, m = int(parts[0]), int(parts[1])
        return date(y, m, 1)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="month inválido",
        ) from e


async def _commission_scope(
    session: AsyncSession,
    user: User,
) -> list[UUID] | None:
    if has_capability(user, Capability.COMMISSIONS_MANAGE.value):
        return None
    return await commission_service.employee_ids_for_user(
        session, tenant_id=user.tenant_id, user_id=user.id
    )


def _can_view_entry(user: User, *, salesperson_id: UUID, scope: list[UUID] | None) -> bool:
    if has_capability(user, Capability.COMMISSIONS_MANAGE.value):
        return True
    if scope is None:
        return True
    return salesperson_id in scope


@router.get("/summary", response_model=CommissionSummaryOut)
async def commissions_summary_route(
    session: Annotated[AsyncSession, Depends(get_db_with_tenant)],
    current: Annotated[User, Depends(require_capability(Capability.COMMISSIONS_VIEW.value))],
    month: Annotated[str | None, Query()] = None,
) -> CommissionSummaryOut:
    scope = await _commission_scope(session, current)
    m = _parse_month(month)
    s = await commission_service.commission_summary(
        session, tenant_id=current.tenant_id, month=m, scope_salesperson_ids=scope
    )
    return CommissionSummaryOut(
        total_pending=s.total_pending,
        total_paid=s.total_paid,
        total_cancelled=s.total_cancelled,
        count_pending=s.count_pending,
        count_paid=s.count_paid,
    )


@router.get("", response_model=list[CommissionEntryOut])
async def list_commissions_route(
    session: Annotated[AsyncSession, Depends(get_db_with_tenant)],
    current: Annotated[User, Depends(require_capability(Capability.COMMISSIONS_VIEW.value))],
    salesperson_id: Annotated[UUID | None, Query()] = None,
    payment_status: Annotated[str | None, Query()] = None,
    date_from: Annotated[date | None, Query()] = None,
    date_to: Annotated[date | None, Query()] = None,
) -> list[CommissionEntryOut]:
    scope = await _commission_scope(session, current)
    rows = await commission_service.list_commission_entries(
        session,
        tenant_id=current.tenant_id,
        salesperson_id=salesperson_id,
        payment_status=payment_status,
        date_from=date_from,
        date_to=date_to,
        scope_salesperson_ids=scope,
    )
    return [commission_entry_to_out(r) for r in rows]


@router.get("/{commission_id}", response_model=CommissionEntryOut)
async def get_commission_route(
    commission_id: UUID,
    session: Annotated[AsyncSession, Depends(get_db_with_tenant)],
    current: Annotated[User, Depends(require_capability(Capability.COMMISSIONS_VIEW.value))],
) -> CommissionEntryOut:
    scope = await _commission_scope(session, current)
    row = await commission_service.get_commission_entry(
        session, tenant_id=current.tenant_id, commission_id=commission_id
    )
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Comissão não encontrada",
        )
    if not _can_view_entry(current, salesperson_id=row.salesperson_id, scope=scope):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Sem acesso a esta comissão",
        )
    return commission_entry_to_out(row)


@router.patch("/{commission_id}/mark-as-paid", response_model=CommissionEntryOut)
async def mark_commission_paid_route(
    commission_id: UUID,
    session: Annotated[AsyncSession, Depends(get_db_with_tenant)],
    current: Annotated[User, Depends(require_capability(Capability.COMMISSIONS_MANAGE.value))],
) -> CommissionEntryOut:
    try:
        row = await commission_service.mark_commission_paid(
            session, tenant_id=current.tenant_id, commission_id=commission_id
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from e
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Comissão não encontrada",
        )
    row = await commission_service.get_commission_entry(
        session, tenant_id=current.tenant_id, commission_id=row.id
    )
    assert row is not None
    return commission_entry_to_out(row)
