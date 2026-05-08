from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class VehicleCreate(BaseModel):
    brand: str = Field(default="", max_length=120)
    model: str = Field(default="", max_length=120)
    model_year: int | None = Field(default=None, ge=1900, le=2100)
    plate: str | None = Field(default=None, max_length=32)
    purchase_amount: Decimal | None = None
    planned_sale_price: Decimal | None = Field(default=None, ge=0)
    assigned_user_id: UUID | None = None
    notes: str | None = Field(default=None, max_length=16000)
    mileage_km: int | None = Field(default=None, ge=0, le=2_000_000)
    color: str | None = Field(default=None, max_length=64)
    fuel_type: str | None = Field(default=None, max_length=48)
    transmission: str | None = Field(default=None, max_length=48)
    external_reference: str | None = Field(default=None, max_length=64)
    fipe_codigo: str | None = Field(default=None, max_length=16)
    reference_fipe_price: Decimal | None = Field(default=None, ge=0)
    fipe_reference_month: str | None = Field(default=None, max_length=80)
    min_sale_margin_percent: Decimal = Field(default=Decimal("5.00"), ge=0, le=100)


class VehicleUpdate(BaseModel):
    brand: str | None = Field(default=None, max_length=120)
    model: str | None = Field(default=None, max_length=120)
    model_year: int | None = Field(default=None, ge=1900, le=2100)
    plate: str | None = Field(default=None, max_length=32)
    purchase_amount: Decimal | None = None
    planned_sale_price: Decimal | None = Field(default=None, ge=0)
    assigned_user_id: UUID | None = None
    notes: str | None = Field(default=None, max_length=16000)
    mileage_km: int | None = Field(default=None, ge=0, le=2_000_000)
    color: str | None = Field(default=None, max_length=64)
    fuel_type: str | None = Field(default=None, max_length=48)
    transmission: str | None = Field(default=None, max_length=48)
    external_reference: str | None = Field(default=None, max_length=64)
    fipe_codigo: str | None = Field(default=None, max_length=16)
    reference_fipe_price: Decimal | None = Field(default=None, ge=0)
    fipe_reference_month: str | None = Field(default=None, max_length=80)
    min_sale_margin_percent: Decimal | None = Field(default=None, ge=0, le=100)


class VehicleOut(BaseModel):
    id: UUID
    tenant_id: UUID
    brand: str
    model: str
    model_year: int | None
    plate: str | None
    purchase_amount: Decimal | None
    planned_sale_price: Decimal | None = None
    min_sale_margin_percent: Decimal = Field(default=Decimal("5.00"))
    fipe_codigo: str | None = None
    reference_fipe_price: Decimal | None = None
    fipe_reference_month: str | None = None
    min_sale_total_cost: Decimal | None = None
    min_sale_price: Decimal | None = None
    min_sale_fipe_delta: Decimal | None = None
    state: str
    stock_start_at: datetime | None
    assigned_user_id: UUID | None
    notes: str | None
    external_reference: str | None = None
    imported_from: str | None = None
    last_import_sync: datetime | None = None
    mileage_km: int | None = None
    color: str | None = None
    fuel_type: str | None = None
    transmission: str | None = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class VehicleTransitionRequest(BaseModel):
    to_state: str = Field(..., max_length=32)
    reason: str | None = Field(default=None, max_length=4000)


class VehicleStateTransitionOut(BaseModel):
    id: UUID
    vehicle_id: UUID
    from_state: str
    to_state: str
    reason: str | None
    actor_user_id: UUID | None
    occurred_at: datetime

    model_config = ConfigDict(from_attributes=True)


class TenantVehicleKpiOut(BaseModel):
    vehicles_considered: int
    sold_count: int
    cancelled_count: int
    in_pipeline_with_stock: int
    avg_seconds_total_operational_sold: float | None
    avg_seconds_in_preparation_sold: float | None
    avg_seconds_disponivel_sold: float | None
    vehicles_com_referencia_fipe: int = Field(
        default=0,
        description="Veículos com preço de referência FIPE preenchido (J2).",
    )
    vehicles_com_codigo_fipe: int = Field(
        default=0,
        description="Veículos com código FIPE preenchido.",
    )
    nota_fipe: str = Field(
        default="A referência FIPE é indicativa; não deve ser a única base para decisão crítica.",
    )


class VehicleCmvCategoryLineOut(BaseModel):
    vehicle_cost_category_id: UUID | None
    slug: str
    name: str
    total: Decimal


class VehicleCmvSummaryOut(BaseModel):
    vehicle_id: UUID
    purchase_amount_cadastro: Decimal | None
    total_despesas_lançamentos: Decimal
    by_category: list[VehicleCmvCategoryLineOut]
    cmv_total: Decimal
    nota: str = Field(
        description="Orientação para evitar dupla contagem entre compra no cadastro e lançamentos.",
    )


class VehicleMinSalePriceOut(BaseModel):
    vehicle_id: UUID
    purchase_amount_cadastro: Decimal
    direct_costs_total: Decimal
    cmv_total: Decimal = Field(description="CMV (compra + despesas diretas do veículo).")
    allocated_total: Decimal = Field(
        description="Rateio acumulado de custos da loja atribuído ao veículo."
    )
    total_cost: Decimal = Field(description="Custo total = CMV + rateio.")
    breakeven_price: Decimal = Field(
        description="Preço mínimo para não ter prejuízo (= custo total)."
    )
    min_price_5pct_margin: Decimal = Field(
        description="Preço mínimo para atingir ≥ 5% de margem sobre o preço de venda."
    )
    margin_percent_used: Decimal = Field(
        description="Percentual de margem mínima usado no cálculo do preço sugerido."
    )
    reference_fipe_price: Decimal | None = Field(
        default=None, description="Referência FIPE registada na ficha (se existir)."
    )
    fipe_vs_cost_delta: Decimal | None = Field(
        default=None,
        description=(
            "FIPE − custo total. Positivo = FIPE acima do custo (margem disponível). "
            "Negativo = FIPE abaixo do custo (venda abaixo do custo para seguir a FIPE)."
        ),
    )
