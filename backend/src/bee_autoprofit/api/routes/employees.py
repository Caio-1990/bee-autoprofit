"""Épico R — CRUD de funcionários."""

from __future__ import annotations

from datetime import date
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from bee_autoprofit.api.deps import get_db_with_tenant, require_capability
from bee_autoprofit.api.schemas.commission import SalespersonPerformanceOut
from bee_autoprofit.api.schemas.employee import (
    EmployeeCreate,
    EmployeeOut,
    EmployeeUpdate,
    SalespersonConfigCreate,
    SalespersonConfigOut,
    employee_to_out,
)
from bee_autoprofit.application import commission_service, employee_service
from bee_autoprofit.domain.capabilities import Capability
from bee_autoprofit.infrastructure.models.user import User

router = APIRouter(prefix="/employees", tags=["employees"])

EMPLOYEE_NOT_FOUND = HTTPException(
    status_code=status.HTTP_404_NOT_FOUND,
    detail="Funcionário não encontrado.",
)


def _month_first(s: str | None) -> date:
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
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="month inválido") from e


@router.get("/salespeople", response_model=list[EmployeeOut])
async def list_salespeople_route(
    session: Annotated[AsyncSession, Depends(get_db_with_tenant)],
    current: Annotated[User, Depends(require_capability(Capability.EMPLOYEES_READ.value))],
) -> list[EmployeeOut]:
    rows = await employee_service.list_salespeople(session, tenant_id=current.tenant_id)
    return [
        employee_to_out(e, user_email=em, salesperson_cfg=e.salesperson_config)
        for e, em in rows
    ]


@router.get("/mechanics", response_model=list[EmployeeOut])
async def list_mechanics_route(
    session: Annotated[AsyncSession, Depends(get_db_with_tenant)],
    current: Annotated[User, Depends(require_capability(Capability.EMPLOYEES_READ.value))],
) -> list[EmployeeOut]:
    rows = await employee_service.list_mechanics(session, tenant_id=current.tenant_id)
    return [
        employee_to_out(e, user_email=em, salesperson_cfg=e.salesperson_config)
        for e, em in rows
    ]


@router.get("/{employee_id}/performance", response_model=SalespersonPerformanceOut)
async def employee_performance_route(
    employee_id: UUID,
    session: Annotated[AsyncSession, Depends(get_db_with_tenant)],
    current: Annotated[User, Depends(require_capability(Capability.COMMISSIONS_VIEW.value))],
    month: Annotated[str | None, Query()] = None,
) -> SalespersonPerformanceOut:
    emp = await employee_service.get_employee_for_tenant(
        session, tenant_id=current.tenant_id, employee_id=employee_id
    )
    if emp is None:
        raise EMPLOYEE_NOT_FOUND
    if not commission_service.user_can_view_employee_performance(current, employee=emp):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Sem acesso a esta performance",
        )
    m = _month_first(month)
    perf = await commission_service.salesperson_performance_for_month(
        session, tenant_id=current.tenant_id, employee_id=employee_id, year=m.year, month=m.month
    )
    if perf is None:
        raise EMPLOYEE_NOT_FOUND
    return SalespersonPerformanceOut(
        employee_id=perf.employee_id,
        employee_name=perf.employee_name,
        month=perf.month,
        total_sales=perf.total_sales,
        sales_count=perf.sales_count,
        monthly_target=perf.monthly_target,
        target_percentage=perf.target_percentage,
        total_commissions=perf.total_commissions,
        commissions_paid=perf.commissions_paid,
        commissions_pending=perf.commissions_pending,
    )


@router.get("", response_model=list[EmployeeOut])
async def list_employees_route(
    session: Annotated[AsyncSession, Depends(get_db_with_tenant)],
    current: Annotated[User, Depends(require_capability(Capability.EMPLOYEES_READ.value))],
    employee_type: Annotated[str | None, Query()] = None,
    is_active: Annotated[bool | None, Query()] = None,
    search: Annotated[str | None, Query()] = None,
) -> list[EmployeeOut]:
    rows = await employee_service.list_employees(
        session,
        tenant_id=current.tenant_id,
        employee_type=employee_type,
        is_active=is_active,
        search=search,
    )
    return [
        employee_to_out(e, user_email=em, salesperson_cfg=e.salesperson_config)
        for e, em in rows
    ]


@router.post("", response_model=EmployeeOut, status_code=status.HTTP_201_CREATED)
async def create_employee_route(
    body: EmployeeCreate,
    session: Annotated[AsyncSession, Depends(get_db_with_tenant)],
    current: Annotated[User, Depends(require_capability(Capability.EMPLOYEES_MANAGE.value))],
) -> EmployeeOut:
    try:
        emp = await employee_service.create_employee(
            session,
            tenant_id=current.tenant_id,
            full_name=body.full_name,
            cpf_raw=body.cpf,
            email=str(body.email) if body.email else None,
            phone=body.phone,
            employee_type=body.employee_type,
            hire_date=body.hire_date,
            notes=body.notes,
            user_id=body.user_id,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from e
    uemail = None
    if emp.user_id:
        u = await session.get(User, emp.user_id)
        uemail = u.email if u else None
    return employee_to_out(emp, user_email=uemail, salesperson_cfg=emp.salesperson_config)


@router.get("/{employee_id}", response_model=EmployeeOut)
async def get_employee_route(
    employee_id: UUID,
    session: Annotated[AsyncSession, Depends(get_db_with_tenant)],
    current: Annotated[User, Depends(require_capability(Capability.EMPLOYEES_READ.value))],
) -> EmployeeOut:
    emp = await employee_service.get_employee_for_tenant(
        session, tenant_id=current.tenant_id, employee_id=employee_id
    )
    if emp is None:
        raise EMPLOYEE_NOT_FOUND
    uemail = None
    if emp.user_id:
        u = await session.get(User, emp.user_id)
        uemail = u.email if u else None
    return employee_to_out(emp, user_email=uemail, salesperson_cfg=emp.salesperson_config)


@router.patch("/{employee_id}", response_model=EmployeeOut)
async def update_employee_route(
    employee_id: UUID,
    body: EmployeeUpdate,
    session: Annotated[AsyncSession, Depends(get_db_with_tenant)],
    current: Annotated[User, Depends(require_capability(Capability.EMPLOYEES_MANAGE.value))],
) -> EmployeeOut:
    emp = await employee_service.get_employee_for_tenant(
        session, tenant_id=current.tenant_id, employee_id=employee_id
    )
    if emp is None:
        raise EMPLOYEE_NOT_FOUND
    patch = body.model_dump(exclude_unset=True)
    try:
        emp = await employee_service.update_employee(
            session, tenant_id=current.tenant_id, employee=emp, patch=patch
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from e
    uemail = None
    if emp.user_id:
        u = await session.get(User, emp.user_id)
        uemail = u.email if u else None
    return employee_to_out(emp, user_email=uemail, salesperson_cfg=emp.salesperson_config)


@router.delete("/{employee_id}", response_model=EmployeeOut)
async def deactivate_employee_route(
    employee_id: UUID,
    session: Annotated[AsyncSession, Depends(get_db_with_tenant)],
    current: Annotated[User, Depends(require_capability(Capability.EMPLOYEES_MANAGE.value))],
) -> EmployeeOut:
    emp = await employee_service.get_employee_for_tenant(
        session, tenant_id=current.tenant_id, employee_id=employee_id
    )
    if emp is None:
        raise EMPLOYEE_NOT_FOUND
    emp = await employee_service.deactivate_employee(session, employee=emp)
    uemail = None
    if emp.user_id:
        u = await session.get(User, emp.user_id)
        uemail = u.email if u else None
    return employee_to_out(emp, user_email=uemail, salesperson_cfg=emp.salesperson_config)


@router.post("/{employee_id}/salesperson-config", response_model=SalespersonConfigOut)
async def upsert_salesperson_config_route(
    employee_id: UUID,
    body: SalespersonConfigCreate,
    session: Annotated[AsyncSession, Depends(get_db_with_tenant)],
    current: Annotated[User, Depends(require_capability(Capability.EMPLOYEES_MANAGE.value))],
) -> SalespersonConfigOut:
    emp = await employee_service.get_employee_for_tenant(
        session, tenant_id=current.tenant_id, employee_id=employee_id
    )
    if emp is None:
        raise EMPLOYEE_NOT_FOUND
    try:
        cfg = await employee_service.upsert_salesperson_config(
            session, tenant_id=current.tenant_id, employee=emp, body=body
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from e
    return SalespersonConfigOut.model_validate(cfg)


@router.get("/{employee_id}/salesperson-config", response_model=SalespersonConfigOut | None)
async def get_salesperson_config_route(
    employee_id: UUID,
    session: Annotated[AsyncSession, Depends(get_db_with_tenant)],
    current: Annotated[User, Depends(require_capability(Capability.EMPLOYEES_READ.value))],
) -> SalespersonConfigOut | None:
    emp = await employee_service.get_employee_for_tenant(
        session, tenant_id=current.tenant_id, employee_id=employee_id
    )
    if emp is None:
        raise EMPLOYEE_NOT_FOUND
    cfg = emp.salesperson_config
    return SalespersonConfigOut.model_validate(cfg) if cfg else None


@router.delete("/{employee_id}/salesperson-config", status_code=status.HTTP_204_NO_CONTENT)
async def delete_salesperson_config_route(
    employee_id: UUID,
    session: Annotated[AsyncSession, Depends(get_db_with_tenant)],
    current: Annotated[User, Depends(require_capability(Capability.EMPLOYEES_MANAGE.value))],
) -> None:
    emp = await employee_service.get_employee_for_tenant(
        session, tenant_id=current.tenant_id, employee_id=employee_id
    )
    if emp is None:
        raise EMPLOYEE_NOT_FOUND
    await employee_service.delete_salesperson_config(session, employee=emp)
