from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, Field

from bee_autoprofit.infrastructure.models.daily_cash_session import DailyCashSession


class CashDayMovementOut(BaseModel):
    total_entradas: Decimal
    total_saidas: Decimal
    saldo_movimento: Decimal
    num_lancamentos: int


class DailyCashSessionOut(BaseModel):
    id: UUID
    tenant_id: UUID
    business_date: date
    opening_balance: Decimal
    closing_balance: Decimal | None
    status: str
    notes_open: str | None
    notes_close: str | None
    opened_at: datetime
    opened_by_user_id: UUID | None
    closed_at: datetime | None
    closed_by_user_id: UUID | None

    model_config = {"from_attributes": True}


class CashDayDetailOut(BaseModel):
    session: DailyCashSessionOut | None
    movement: CashDayMovementOut
    saldo_esperado_fecho: Decimal = Field(
        description="Abertura + entradas − saídas (lançamentos quitados nesta data de pagamento).",
    )
    diferenca_conferencia: Decimal | None = Field(
        default=None,
        description="Fecho físico − esperado (apenas quando a sessão está fechada).",
    )


class DailyCashSessionOpenBody(BaseModel):
    business_date: date
    opening_balance: Decimal = Field(default=Decimal("0"), ge=0)
    notes_open: str | None = Field(default=None, max_length=4000)


class DailyCashSessionCloseBody(BaseModel):
    closing_balance: Decimal
    notes_close: str | None = Field(default=None, max_length=4000)


def daily_cash_session_to_out(row: DailyCashSession) -> DailyCashSessionOut:
    return DailyCashSessionOut.model_validate(row)
