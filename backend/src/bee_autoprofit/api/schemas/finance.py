from __future__ import annotations

from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Self
from uuid import UUID

from pydantic import BaseModel, Field, model_validator

from bee_autoprofit.domain.finance import (
    FinanceReportMode,
    FinancialEntryStatus,
    FinancialEntryType,
    FinancialSeriesKind,
    cash_status_settled,
    compute_situacao_pagamento,
)
from bee_autoprofit.infrastructure.models.financial_entry import FinancialEntry


class VehicleCostCategoryOut(BaseModel):
    id: UUID
    tenant_id: UUID
    slug: str
    name: str
    sort_order: int
    is_active: bool

    model_config = {"from_attributes": True}


class VehicleCostCategoryCreate(BaseModel):
    slug: str = Field(..., min_length=1, max_length=64)
    name: str = Field(..., min_length=1, max_length=160)
    sort_order: int = Field(default=50, ge=0, le=9999)


class FinancialEntryCreate(BaseModel):
    data_competencia: date
    data_pagamento: date | None = None
    amount: Decimal = Field(gt=0)
    tipo: FinancialEntryType
    status: FinancialEntryStatus
    vehicle_id: UUID | None = None
    vehicle_cost_category_id: UUID | None = None
    category: str | None = Field(default=None, max_length=120)
    description: str | None = None
    schedule_mode: FinancialSeriesKind = FinancialSeriesKind.pontual
    installment_total: int | None = Field(
        default=None,
        ge=2,
        le=120,
        description="Nº de competências mensais (parcelado ou recorrente com plano).",
    )
    exclude_from_shop_allocation: bool = Field(
        default=False,
        description="Se true, despesa sem veículo não entra no total do rateio mensal da loja.",
    )
    cash_register_id: UUID | None = None

    def _validate_first_row_of_plan(self) -> None:
        """Regras da 1.ª parcela/mês (demais são sempre pendentes, criadas no serviço)."""
        if cash_status_settled(self.status.value) and self.data_pagamento is None:
            raise ValueError("Na 1.ª parcela: quitados exigem data de pagamento.")
        if not cash_status_settled(self.status.value) and self.data_pagamento is not None:
            raise ValueError("Na 1.ª parcela pendente: deixe a data de pagamento em branco.")

    @model_validator(mode="after")
    def validate_schedule(self) -> Self:
        if self.schedule_mode == FinancialSeriesKind.parcelado:
            if self.installment_total is None:
                raise ValueError("Parcelamento exige installment_total (nº de parcelas, 2–120).")
            self._validate_first_row_of_plan()
        elif self.schedule_mode == FinancialSeriesKind.recorrente:
            if self.installment_total is not None:
                self._validate_first_row_of_plan()
        elif self.installment_total is not None:
            raise ValueError(
                "installment_total só se aplica em modo parcelado ou recorrente com plano mensal.",
            )
        return self


class FinancialEntryUpdate(BaseModel):
    data_competencia: date | None = None
    data_pagamento: date | None = None
    amount: Decimal | None = Field(default=None, gt=0)
    tipo: FinancialEntryType | None = None
    status: FinancialEntryStatus | None = None
    vehicle_id: UUID | None = None
    vehicle_cost_category_id: UUID | None = None
    category: str | None = Field(default=None, max_length=120)
    description: str | None = None
    exclude_from_shop_allocation: bool | None = None
    cash_register_id: UUID | None = None


class FinancialEntryEditIn(BaseModel):
    description: str | None = None
    amount: Decimal | None = Field(default=None, gt=0)
    category_id: UUID | None = None
    payment_method_id: UUID | None = None
    transaction_date: date | None = None
    notes: str | None = None
    reason: str = Field(..., min_length=1)


class FinancialEntryEditHistoryItemOut(BaseModel):
    id: UUID
    financial_entry_id: UUID
    edited_by_user_id: UUID | None
    edited_by_user_name: str | None = None
    edited_at: datetime
    changes_json: dict
    reason: str
    action: str = "edited"

    model_config = {"from_attributes": True}


class FinancialEntryOut(BaseModel):
    id: UUID
    tenant_id: UUID
    data_competencia: date
    data_pagamento: date | None
    amount: Decimal
    tipo: str
    status: str
    vehicle_id: UUID | None
    vehicle_cost_category_id: UUID | None = None
    cost_category_slug: str | None = None
    cost_category_name: str | None = None
    category: str | None
    description: str | None
    created_by_user_id: UUID | None = None
    updated_by_user_id: UUID | None = None
    sale_id: UUID | None = None
    counterpart_entry_id: UUID | None = None
    cash_register_id: UUID | None = None
    series_kind: str = "pontual"
    parent_entry_id: UUID | None = None
    installment_index: int | None = None
    installment_total: int | None = None
    exclude_from_shop_allocation: bool = False
    situacao: str = Field(
        description="quitado | em_aberto | atrasado (derivado de estado e data de competência).",
    )

    model_config = {"from_attributes": True}


def financial_entry_to_out(
    entry: FinancialEntry,
    *,
    today: date | None = None,
) -> FinancialEntryOut:
    cc = entry.cost_category
    tday = today if today is not None else datetime.now(UTC).date()
    situacao = compute_situacao_pagamento(
        tipo=entry.tipo,
        status=entry.status,
        data_competencia=entry.data_competencia,
        today=tday,
    )
    return FinancialEntryOut(
        id=entry.id,
        tenant_id=entry.tenant_id,
        data_competencia=entry.data_competencia,
        data_pagamento=entry.data_pagamento,
        amount=entry.amount,
        tipo=entry.tipo,
        status=entry.status,
        vehicle_id=entry.vehicle_id,
        vehicle_cost_category_id=entry.vehicle_cost_category_id,
        cost_category_slug=cc.slug if cc else None,
        cost_category_name=cc.name if cc else None,
        category=entry.category,
        description=entry.description,
        created_by_user_id=entry.created_by_user_id,
        updated_by_user_id=entry.updated_by_user_id,
        sale_id=entry.sale_id,
        counterpart_entry_id=entry.counterpart_entry_id,
        cash_register_id=entry.cash_register_id,
        series_kind=entry.series_kind,
        parent_entry_id=entry.parent_entry_id,
        installment_index=entry.installment_index,
        installment_total=entry.installment_total,
        exclude_from_shop_allocation=entry.exclude_from_shop_allocation,
        situacao=situacao,
    )


class FinancialEntryCreateResponse(BaseModel):
    """Sempre uma lista: 1 lançamento em modo pontual/recorrente; N em parcelado."""

    entries: list[FinancialEntryOut]


class FinancialEntrySeriesItemOut(BaseModel):
    id: UUID
    installment_index: int | None = None
    installment_total: int | None = None
    data_competencia: date
    data_pagamento: date | None = None
    amount: Decimal
    status: str
    can_delete: bool


class FinancialEntryDeleteIn(BaseModel):
    reason: str = Field(..., min_length=1)


class FinancialEntrySeriesEditIn(BaseModel):
    description: str | None = None
    amount: Decimal | None = Field(default=None, gt=0)
    category_id: UUID | None = None
    vehicle_id: UUID | None = None
    transaction_date: date | None = None
    installment_total: int | None = Field(default=None, ge=2, le=120)
    series_kind: FinancialSeriesKind | None = None
    reason: str = Field(..., min_length=1)


class FinancialEntrySeriesPreviewOut(BaseModel):
    root_entry_id: UUID
    updated_count: int
    created_count: int
    deleted_count: int
    locked_paid_count: int
    current_total_amount: Decimal
    projected_total_amount: Decimal
    updated_entry_ids: list[UUID]
    created_installments: list[int]
    deleted_entry_ids: list[UUID]


class FinanceReportSummaryOut(BaseModel):
    mode: FinanceReportMode
    mode_label: str = Field(
        description="Rótulo explícito do modo (caixa vs competência) para relatórios e UI.",
    )
    date_from: date
    date_to: date
    total_receitas: Decimal
    total_despesas: Decimal
    saldo: Decimal
    lançamentos_considerados: int


class BankAccountOut(BaseModel):
    id: UUID
    tenant_id: UUID
    bank_code: str | None
    bank_name: str
    branch: str | None
    account_number: str | None
    account_type: str
    nickname: str
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class BankAccountCreate(BaseModel):
    bank_code: str | None = Field(default=None, max_length=8)
    bank_name: str = Field(..., min_length=1, max_length=120)
    branch: str | None = Field(default=None, max_length=32)
    account_number: str | None = Field(default=None, max_length=64)
    account_type: str = Field(..., min_length=1, max_length=24)
    nickname: str = Field(..., min_length=1, max_length=120)


class BankAccountUpdate(BaseModel):
    bank_code: str | None = Field(default=None, max_length=8)
    bank_name: str | None = Field(default=None, min_length=1, max_length=120)
    branch: str | None = Field(default=None, max_length=32)
    account_number: str | None = Field(default=None, max_length=64)
    account_type: str | None = Field(default=None, min_length=1, max_length=24)
    nickname: str | None = Field(default=None, min_length=1, max_length=120)
    is_active: bool | None = None


class CashRegisterOut(BaseModel):
    id: UUID
    tenant_id: UUID
    bank_account_id: UUID
    opened_at: datetime
    opened_by_user_id: UUID | None
    opening_balance: Decimal
    closed_at: datetime | None
    closed_by_user_id: UUID | None
    closing_balance: Decimal | None
    calculated_balance: Decimal | None
    discrepancy: Decimal | None
    status: str
    notes: str | None

    model_config = {"from_attributes": True}


class CashRegisterOpenIn(BaseModel):
    bank_account_id: UUID
    opening_balance: Decimal = Field(..., ge=0)
    notes: str | None = Field(default=None, max_length=4000)


class CashRegisterCloseIn(BaseModel):
    closing_balance: Decimal
    notes: str | None = Field(default=None, max_length=4000)


class CashRegisterSummaryOut(BaseModel):
    open_registers: int
    total_opening_balance: Decimal
    total_calculated_balance: Decimal
