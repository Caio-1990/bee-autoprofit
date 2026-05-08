"""Funcionários (Épico R) e configuração de vendedor."""

from __future__ import annotations

from datetime import UTC, date, datetime
from uuid import UUID

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from bee_autoprofit.api.schemas.employee import SalespersonConfigCreate
from bee_autoprofit.domain.cpf import normalize_cpf_digits
from bee_autoprofit.domain.employee_types import EmployeeType
from bee_autoprofit.infrastructure.models.employee import Employee
from bee_autoprofit.infrastructure.models.salesperson_config import SalespersonConfig
from bee_autoprofit.infrastructure.models.user import User


def _utcnow() -> datetime:
    return datetime.now(UTC)


def _today() -> date:
    return datetime.now(UTC).date()


async def _get_user_same_tenant(session: AsyncSession, *, tenant_id: UUID, user_id: UUID) -> User | None:
    u = await session.get(User, user_id)
    if u is None or u.tenant_id != tenant_id:
        return None
    return u


async def get_employee_for_tenant(
    session: AsyncSession, *, tenant_id: UUID, employee_id: UUID
) -> Employee | None:
    stmt = (
        select(Employee)
        .where(Employee.tenant_id == tenant_id, Employee.id == employee_id)
        .options(selectinload(Employee.salesperson_config))
    )
    return (await session.execute(stmt)).scalar_one_or_none()


async def list_employees(
    session: AsyncSession,
    *,
    tenant_id: UUID,
    employee_type: str | None = None,
    is_active: bool | None = None,
    search: str | None = None,
) -> list[tuple[Employee, str | None]]:
    stmt = (
        select(Employee, User.email)
        .outerjoin(User, Employee.user_id == User.id)
        .where(Employee.tenant_id == tenant_id)
        .options(selectinload(Employee.salesperson_config))
        .order_by(Employee.full_name.asc())
    )
    if employee_type:
        stmt = stmt.where(Employee.employee_type == employee_type)
    if is_active is not None:
        stmt = stmt.where(Employee.is_active == is_active)
    if search and search.strip():
        term = f"%{search.strip()}%"
        digits = "".join(c for c in search if c.isdigit())
        conds = [Employee.full_name.ilike(term)]
        if len(digits) >= 3:
            conds.append(Employee.cpf.contains(digits[:11]))
        stmt = stmt.where(or_(*conds))
    rows = (await session.execute(stmt)).all()
    return [(e, email) for e, email in rows]


async def create_employee(
    session: AsyncSession,
    *,
    tenant_id: UUID,
    full_name: str,
    cpf_raw: str,
    email: str | None,
    phone: str | None,
    employee_type: str,
    hire_date: date | None,
    notes: str | None,
    user_id: UUID | None,
) -> Employee:
    try:
        EmployeeType(employee_type)
    except ValueError as e:
        raise ValueError("Tipo de funcionário inválido.") from e
    cpf = normalize_cpf_digits(cpf_raw)
    dup = await session.execute(
        select(Employee.id).where(Employee.tenant_id == tenant_id, Employee.cpf == cpf),
    )
    if dup.scalar_one_or_none() is not None:
        raise ValueError("Já existe um funcionário com este CPF nesta loja.")

    if user_id is not None:
        u = await _get_user_same_tenant(session, tenant_id=tenant_id, user_id=user_id)
        if u is None:
            raise ValueError("Utilizador inválido ou de outra loja.")
        clash = await session.execute(
            select(Employee.id).where(Employee.tenant_id == tenant_id, Employee.user_id == user_id),
        )
        if clash.scalar_one_or_none() is not None:
            raise ValueError("Este utilizador já está vinculado a outro funcionário.")

    now = _utcnow()
    emp = Employee(
        tenant_id=tenant_id,
        user_id=user_id,
        full_name=full_name.strip(),
        cpf=cpf,
        email=str(email).strip() if email else None,
        phone=phone.strip() if phone else None,
        employee_type=employee_type,
        is_active=True,
        hire_date=hire_date,
        termination_date=None,
        notes=notes.strip() if notes else None,
        created_at=now,
        updated_at=now,
    )
    session.add(emp)
    await session.flush()
    await session.refresh(emp, ["salesperson_config"])
    return emp


async def update_employee(
    session: AsyncSession,
    *,
    tenant_id: UUID,
    employee: Employee,
    patch: dict,
) -> Employee:
    if "full_name" in patch and patch["full_name"] is not None:
        employee.full_name = str(patch["full_name"]).strip()
    if "cpf" in patch and patch["cpf"] is not None:
        cpf = normalize_cpf_digits(str(patch["cpf"]))
        r = await session.execute(
            select(Employee.id).where(
                Employee.tenant_id == tenant_id,
                Employee.cpf == cpf,
                Employee.id != employee.id,
            ),
        )
        if r.scalar_one_or_none() is not None:
            raise ValueError("Já existe um funcionário com este CPF nesta loja.")
        employee.cpf = cpf
    if "email" in patch:
        employee.email = str(patch["email"]).strip() if patch["email"] else None
    if "phone" in patch:
        employee.phone = str(patch["phone"]).strip() if patch["phone"] else None
    if "hire_date" in patch:
        employee.hire_date = patch["hire_date"]
    if "termination_date" in patch:
        employee.termination_date = patch["termination_date"]
    if "notes" in patch:
        employee.notes = str(patch["notes"]).strip() if patch["notes"] else None
    if "user_id" in patch:
        uid = patch["user_id"]
        if uid is None:
            employee.user_id = None
        else:
            u = await _get_user_same_tenant(session, tenant_id=tenant_id, user_id=uid)
            if u is None:
                raise ValueError("Utilizador inválido ou de outra loja.")
            clash = await session.execute(
                select(Employee.id).where(
                    Employee.tenant_id == tenant_id,
                    Employee.user_id == uid,
                    Employee.id != employee.id,
                ),
            )
            if clash.scalar_one_or_none() is not None:
                raise ValueError("Este utilizador já está vinculado a outro funcionário.")
            employee.user_id = uid
    if "employee_type" in patch and patch["employee_type"] is not None:
        try:
            EmployeeType(patch["employee_type"])
        except ValueError as e:
            raise ValueError("Tipo de funcionário inválido.") from e
        old = employee.employee_type
        employee.employee_type = patch["employee_type"]
        if old == EmployeeType.vendedor.value and employee.employee_type != EmployeeType.vendedor.value:
            cfg = employee.salesperson_config
            if cfg is not None:
                await session.delete(cfg)
                employee.salesperson_config = None
    if "is_active" in patch and patch["is_active"] is not None:
        employee.is_active = bool(patch["is_active"])
        if not employee.is_active and employee.termination_date is None:
            employee.termination_date = _today()
        if employee.is_active:
            employee.termination_date = None

    employee.updated_at = _utcnow()
    await session.flush()
    await session.refresh(employee, ["salesperson_config"])
    return employee


async def deactivate_employee(session: AsyncSession, *, employee: Employee) -> Employee:
    employee.is_active = False
    if employee.termination_date is None:
        employee.termination_date = _today()
    employee.updated_at = _utcnow()
    await session.flush()
    return employee


async def upsert_salesperson_config(
    session: AsyncSession,
    *,
    tenant_id: UUID,
    employee: Employee,
    body: SalespersonConfigCreate,
) -> SalespersonConfig:
    if employee.employee_type != EmployeeType.vendedor.value:
        raise ValueError("Só vendedores podem ter configuração de comissão.")
    now = _utcnow()
    existing = employee.salesperson_config
    if existing is None:
        cfg = SalespersonConfig(
            tenant_id=tenant_id,
            employee_id=employee.id,
            commission_type=body.commission_type,
            commission_rate=body.commission_rate,
            commission_fixed_value=body.commission_fixed_value,
            monthly_sales_target=body.monthly_sales_target,
            created_at=now,
            updated_at=now,
        )
        session.add(cfg)
        out = cfg
    else:
        existing.commission_type = body.commission_type
        existing.commission_rate = body.commission_rate
        existing.commission_fixed_value = body.commission_fixed_value
        existing.monthly_sales_target = body.monthly_sales_target
        existing.updated_at = now
        out = existing
    await session.flush()
    await session.refresh(employee, ["salesperson_config"])
    return out


async def delete_salesperson_config(session: AsyncSession, *, employee: Employee) -> None:
    cfg = employee.salesperson_config
    if cfg is None:
        return
    await session.delete(cfg)
    await session.flush()


async def list_salespeople(session: AsyncSession, *, tenant_id: UUID) -> list[tuple[Employee, str | None]]:
    return await list_employees(
        session,
        tenant_id=tenant_id,
        employee_type=EmployeeType.vendedor.value,
        is_active=True,
        search=None,
    )


async def list_mechanics(session: AsyncSession, *, tenant_id: UUID) -> list[tuple[Employee, str | None]]:
    return await list_employees(
        session,
        tenant_id=tenant_id,
        employee_type=EmployeeType.mecanico.value,
        is_active=True,
        search=None,
    )


async def get_active_salesperson(
    session: AsyncSession, *, tenant_id: UUID, employee_id: UUID
) -> Employee | None:
    emp = await get_employee_for_tenant(session, tenant_id=tenant_id, employee_id=employee_id)
    if emp is None or not emp.is_active or emp.employee_type != EmployeeType.vendedor.value:
        return None
    return emp
