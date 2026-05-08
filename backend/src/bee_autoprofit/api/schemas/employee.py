"""Épico R — funcionários e configuração de vendedor."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, model_validator

from bee_autoprofit.domain.employee_types import CommissionType


class SalespersonConfigOut(BaseModel):
    id: UUID
    employee_id: UUID
    commission_type: str
    commission_rate: Decimal | None = None
    commission_fixed_value: Decimal | None = None
    monthly_sales_target: Decimal | None = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class EmployeeOut(BaseModel):
    id: UUID
    tenant_id: UUID
    full_name: str
    cpf: str
    email: str | None = None
    phone: str | None = None
    employee_type: str
    is_active: bool
    hire_date: date | None = None
    termination_date: date | None = None
    user_id: UUID | None = None
    user_email: str | None = None
    salesperson_config: SalespersonConfigOut | None = None
    notes: str | None = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class EmployeeCreate(BaseModel):
    full_name: str = Field(..., min_length=1, max_length=200)
    cpf: str = Field(..., min_length=11, max_length=18)
    email: EmailStr | None = None
    phone: str | None = Field(default=None, max_length=32)
    employee_type: Literal[
        "vendedor",
        "mecanico",
        "gerente",
        "assistente",
        "outro",
    ]
    hire_date: date | None = None
    notes: str | None = Field(default=None, max_length=8000)
    user_id: UUID | None = None


class EmployeeUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=1, max_length=200)
    cpf: str | None = Field(default=None, min_length=11, max_length=18)
    email: EmailStr | None = None
    phone: str | None = Field(default=None, max_length=32)
    employee_type: Literal["vendedor", "mecanico", "gerente", "assistente", "outro"] | None = None
    hire_date: date | None = None
    termination_date: date | None = None
    notes: str | None = Field(default=None, max_length=8000)
    user_id: UUID | None = None
    is_active: bool | None = None


class SalespersonConfigCreate(BaseModel):
    commission_type: Literal["percentage", "fixed_value", "hybrid"]
    commission_rate: Decimal | None = Field(default=None, ge=0, le=100)
    commission_fixed_value: Decimal | None = Field(default=None, ge=0)
    monthly_sales_target: Decimal | None = Field(default=None, ge=0)

    @model_validator(mode="after")
    def _commission_rules(self) -> SalespersonConfigCreate:
        ct = CommissionType(self.commission_type)
        if ct == CommissionType.percentage:
            if self.commission_rate is None:
                raise ValueError("commission_rate é obrigatório para commission_type=percentage.")
        elif ct == CommissionType.fixed_value:
            if self.commission_fixed_value is None:
                raise ValueError("commission_fixed_value é obrigatório para commission_type=fixed_value.")
        elif ct == CommissionType.hybrid:
            if self.commission_rate is None or self.commission_fixed_value is None:
                raise ValueError("commission_rate e commission_fixed_value são obrigatórios para hybrid.")
        return self


def salesperson_config_to_out(row: object) -> SalespersonConfigOut:
    return SalespersonConfigOut.model_validate(row)


def employee_to_out(
    emp: object,
    *,
    user_email: str | None,
    salesperson_cfg: object | None,
) -> EmployeeOut:
    from bee_autoprofit.domain.cpf import format_cpf_display

    cfg_out = salesperson_config_to_out(salesperson_cfg) if salesperson_cfg is not None else None
    base = EmployeeOut.model_validate(emp)
    return base.model_copy(
        update={
            "cpf": format_cpf_display(base.cpf) if len(base.cpf) == 11 else base.cpf,
            "user_email": user_email,
            "salesperson_config": cfg_out,
        }
    )
