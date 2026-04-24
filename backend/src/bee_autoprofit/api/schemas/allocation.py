from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, Field

ALLOCATION_RUN_DETAIL_NOTA = (
    "Custos da loja incluídos: despesas (tipo=despesa) sem veículo com data_competência no mês. "
    "Dias elegíveis por veículo: dias civis em UTC em estado em_preparacao ou disponivel, "
    "após stock_start_at, dentro do mês. Reexecutar substitui o rateio anterior do mesmo período."
)


class AllocationRunRequest(BaseModel):
    calendar_year: int = Field(ge=2000, le=2100)
    calendar_month: int = Field(ge=1, le=12)


class AllocationLineOut(BaseModel):
    vehicle_id: UUID
    brand: str | None = None
    model: str | None = None
    plate: str | None = None
    eligible_days: int
    day_share: Decimal
    allocated_amount: Decimal


class AllocationRunDetailOut(BaseModel):
    id: UUID
    tenant_id: UUID
    calendar_year: int
    calendar_month: int
    total_shop_costs: Decimal
    total_eligible_vehicle_days: int
    created_at: datetime
    created_by_user_id: UUID | None
    lines: list[AllocationLineOut]
    nota: str = Field(default=ALLOCATION_RUN_DETAIL_NOTA)
