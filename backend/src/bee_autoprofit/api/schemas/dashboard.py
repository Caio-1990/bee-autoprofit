"""Épico K1 — resposta agregada para o ecrã principal."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, Field

from bee_autoprofit.api.schemas.finance import FinanceReportSummaryOut
from bee_autoprofit.api.schemas.sales_h import SalesMetricsOut
from bee_autoprofit.api.schemas.vehicles import TenantVehicleKpiOut
from bee_autoprofit.domain.vehicle_fipe_compare import fipe_policy_note


class DashboardOverviewOut(BaseModel):
    """
    Visão única: financeiro no modo escolhido (caixa vs competência), KPIs operacionais
    de veículos e vendas do mês civil (sempre por competência de venda nos dados de venda).
    """

    finance_report: FinanceReportSummaryOut = Field(
        description="Totais no intervalo; use `mode` deste bloco como fonte de verdade do modo.",
    )
    vehicle_kpis: TenantVehicleKpiOut
    sales_calendar: SalesMetricsOut = Field(
        description="Métricas de vendas no mês civil (competência da venda).",
    )
    nota: str = Field(
        default=(
            "O modo caixa/competência aplica-se ao bloco finance_report. "
            "sales_calendar usa sempre a data de competência da venda (PRD)."
        ),
    )


class VehicleProfitabilityRowOut(BaseModel):
    """Uma venda fechada no intervalo, com CMV e lucro bruto estimado (venda − CMV)."""

    sale_id: UUID
    vehicle_id: UUID
    brand: str
    model: str
    model_year: int | None
    plate: str | None
    sale_competence_date: date
    total_sale_amount: Decimal
    cmv_total: Decimal
    gross_profit: Decimal
    margin_percent_on_sale: Decimal | None = Field(
        description="Lucro bruto / valor de venda × 100 (vazio se valor de venda for 0).",
    )
    stock_seconds: float | None = Field(
        description="Tempo operacional em stock desde stock_start até venda (PRD 6.7).",
    )
    reference_fipe_price: Decimal | None = Field(
        default=None,
        description="Preço de referência FIPE no cadastro do veículo (se houver).",
    )
    fipe_reference_month: str | None = None
    delta_venda_vs_fipe: Decimal | None = Field(
        default=None,
        description="Valor de venda − referência FIPE (só com referência > 0).",
    )
    percent_venda_sobre_fipe: Decimal | None = Field(
        default=None,
        description="(Venda − FIPE) / FIPE × 100.",
    )
    fipe_position_label: str | None = Field(
        default=None,
        description="Abaixo / acima / alinhado à referência, quando houver preço.",
    )


class VehicleProfitabilityListOut(BaseModel):
    date_from: date
    date_to: date
    sort: str
    rows: list[VehicleProfitabilityRowOut]
    nota: str = Field(
        default=(
            "Período filtra pela data de competência de cada venda. "
            "cmv_total segue a mesma regra que o detalhe de veículo (compra + despesas no veículo)."
        ),
    )
    fipe_policy_note: str = Field(
        default_factory=fipe_policy_note,
        description="Aviso PRD: FIPE não é única base de decisão.",
    )


class VehicleInventoryItemOut(BaseModel):
    """Uma unidade em stock (não vendida) na agregação de valor."""

    vehicle_id: UUID
    plate: str | None = None
    brand: str
    model: str
    planned_sale_price: Decimal | None = Field(
        default=None, description="Preço planejado na ficha (nulo se só custo servir de estimativa)."
    )
    fipe_price: Decimal | None = Field(
        default=None,
        description="Referência FIPE persistida na ficha (`reference_fipe_price`).",
    )
    total_cost: Decimal = Field(description="CMV + rateio acumulado.")
    using_cost_as_fallback: bool = Field(
        description="Verdadeiro quando `planned_sale_price` é nulo e usou-se `total_cost` no total.",
    )


class InventoryValueSummaryOut(BaseModel):
    """Total planejado (com fallback custo) vs soma das referências FIPE preenchidas."""

    total_planned_value: Decimal
    total_fipe_value: Decimal
    difference: Decimal
    difference_percentage: float | None = Field(
        default=None,
        description="(total_planned − total_fipe) / total_fipe × 100; vazio se total_fipe = 0.",
    )
    vehicle_count: int
    vehicles_without_planned_price: int = Field(
        description="Quantidade de unidades sem `planned_sale_price` (estimativa por custo).",
    )
    breakdown: list[VehicleInventoryItemOut]
    fipe_policy_note: str = Field(
        default_factory=fipe_policy_note,
        description="Aviso PRD: FIPE não é única base de decisão.",
    )
