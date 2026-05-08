from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, Field

from bee_autoprofit.domain.finance import FinancialEntryStatus


class SaleOut(BaseModel):
    id: UUID
    tenant_id: UUID
    vehicle_id: UUID
    sale_competence_date: date
    total_amount: Decimal
    seller_user_id: UUID | None
    employee_id: UUID | None = None
    notes: str | None
    created_by_user_id: UUID | None
    created_at: datetime

    model_config = {"from_attributes": True}


class VehicleSaleCloseRequest(BaseModel):
    sale_competence_date: date
    total_amount: Decimal = Field(gt=0)
    data_pagamento: date | None = None
    revenue_status: FinancialEntryStatus = Field(
        description="recebido + data_pagamento ou pendente sem caixa imediato",
    )
    revenue_installments: int | None = Field(
        default=None,
        ge=2,
        le=120,
        description="Receita em N parcelas mensais (a partir da competência); omisso = 1 linha.",
    )
    notes: str | None = Field(default=None, max_length=4000)
    seller_user_id: UUID | None = Field(
        default=None,
        description="Vendedor responsável; por defeito o utilizador autenticado.",
    )
    seller_employee_id: UUID | None = Field(
        default=None,
        description="Funcionário vendedor (Épico R); se tiver user vinculado, preenche seller_user_id quando omisso.",
    )


class VehicleSaleCloseResponse(BaseModel):
    sale: SaleOut
    financial_entry_ids: list[UUID]
    nota: str = Field(
        default=(
            "Comissões (se configuradas) são despesas ligadas à venda; estornos: "
            "POST /finance/sales/{sale_id}/storno (estado do veículo não muda)."
        ),
    )


class SaleLedgerLineOut(BaseModel):
    id: UUID
    tipo: str
    amount: Decimal
    category: str | None
    counterpart_entry_id: UUID | None


class SaleDetailOut(BaseModel):
    sale: SaleOut
    total_receitas: Decimal
    total_comissoes: Decimal
    total_estornos: Decimal
    tem_estorno: bool
    linhas: list[SaleLedgerLineOut]
    nota: str = Field(
        default="Indicadores derivados dos lançamentos (sem flag is_estornado).",
    )


class SaleStornoCreate(BaseModel):
    counterpart_entry_id: UUID = Field(description="ID da linha de receita de venda a estornar")
    amount: Decimal = Field(gt=0)
    data_competencia: date
    data_pagamento: date | None = None
    status: FinancialEntryStatus
    description: str | None = None


class TenantSalesSettingsOut(BaseModel):
    tenant_id: UUID
    commission_sale_percent: Decimal | None
    commission_profit_percent: Decimal | None
    goal_monthly_revenue: Decimal | None
    goal_monthly_profit: Decimal | None

    model_config = {"from_attributes": True}


class TenantSalesSettingsPatch(BaseModel):
    commission_sale_percent: Decimal | None = None
    commission_profit_percent: Decimal | None = None
    goal_monthly_revenue: Decimal | None = None
    goal_monthly_profit: Decimal | None = None


class SalesMetricsOut(BaseModel):
    calendar_year: int
    calendar_month: int
    sales_count: int
    total_sales_amount: Decimal
    total_commission_in_month: Decimal
    goal_monthly_revenue: Decimal | None
    goal_monthly_profit: Decimal | None
    nota: str = Field(
        default=(
            "Vendas por sale_competence_date; comissões por data_competência dos lançamentos."
        ),
    )
