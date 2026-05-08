"""Schemas — comissões de vendedor (Épico S)."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from bee_autoprofit.infrastructure.models.commission_entry import CommissionEntry


class CommissionEntryOut(BaseModel):
    id: UUID
    sale_id: UUID
    salesperson_id: UUID
    salesperson_name: str
    sale_competence_date: date
    sale_amount: Decimal
    commission_type: str
    commission_rate: Decimal | None = None
    commission_fixed_value: Decimal | None = None
    commission_amount: Decimal
    payment_status: str
    paid_at: datetime | None = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


def commission_entry_to_out(row: CommissionEntry) -> CommissionEntryOut:
    sp = row.salesperson
    name = sp.full_name if sp is not None else ""
    sd = row.sale.sale_competence_date if row.sale is not None else None
    if sd is None:
        raise ValueError("commission_entry sem sale carregada")
    return CommissionEntryOut(
        id=row.id,
        sale_id=row.sale_id,
        salesperson_id=row.salesperson_id,
        salesperson_name=name,
        sale_competence_date=sd,
        sale_amount=row.sale_amount,
        commission_type=row.commission_type,
        commission_rate=row.commission_rate,
        commission_fixed_value=row.commission_fixed_value,
        commission_amount=row.commission_amount,
        payment_status=row.payment_status,
        paid_at=row.paid_at,
        created_at=row.created_at,
    )


class CommissionSummaryOut(BaseModel):
    total_pending: Decimal
    total_paid: Decimal
    total_cancelled: Decimal
    count_pending: int
    count_paid: int


class SalespersonPerformanceOut(BaseModel):
    employee_id: UUID
    employee_name: str
    month: str
    total_sales: Decimal
    sales_count: int
    monthly_target: Decimal | None = None
    target_percentage: float | None = None
    total_commissions: Decimal
    commissions_paid: Decimal
    commissions_pending: Decimal
