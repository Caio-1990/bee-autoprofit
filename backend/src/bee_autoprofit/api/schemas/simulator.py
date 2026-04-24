from __future__ import annotations

from decimal import Decimal

from pydantic import BaseModel, Field


class PurchaseSimulationRequest(BaseModel):
    purchase_amount: Decimal = Field(gt=0, description="Valor de aquisição estimado")
    estimated_additional_costs: Decimal = Field(
        default=Decimal("0"),
        ge=0,
        description=(
            "Custos adicionais estimados (preparação, documentação, custos fixos da loja, etc.)"
        ),
    )
    expected_sale_price: Decimal = Field(gt=0, description="Preço de venda esperado para o cenário")
    reference_fipe_price: Decimal | None = Field(
        default=None,
        ge=0,
        description="Opcional: referência FIPE ou preço manual para comparação",
    )
    fipe_codigo: str | None = Field(
        default=None,
        pattern=r"^\d{6}-\d$",
        description=(
            "Código FIPE (ex.: 001004-9). Complementar a reference_fipe_price: "
            "se só este campo for enviado, o preço vem da BrasilAPI."
        ),
    )
    fipe_tabela_referencia: int | None = Field(
        default=None,
        ge=1,
        description="Opcional: código da tabela FIPE na BrasilAPI; omite para tabela mais recente.",
    )


class PurchaseSimulationResponse(BaseModel):
    total_estimated_cost: Decimal
    expected_sale_price: Decimal
    estimated_gross_profit: Decimal
    margin_percent_on_sale: Decimal | None = Field(
        description="Lucro bruto estimado / preço de venda × 100",
    )
    roi_percent_on_invested: Decimal | None = Field(
        description="Lucro bruto estimado / custo total estimado × 100",
    )
    viability: str = Field(description="viavel | margem_baixa | prejuizo_estimado")
    margin_note: str
    fipe_delta_vs_expected_sale: Decimal | None = Field(
        default=None,
        description="Se referência FIPE informada: preço de venda esperado − referência",
    )
    fipe_comparison_note: str | None = None
    fipe_resolvido_via_brasilapi: bool = Field(
        default=False,
        description="True quando reference_fipe_price veio de consulta automática à BrasilAPI.",
    )
    fipe_codigo_consultado: str | None = None
    fipe_tabela_referencia_utilizada: int | None = None
    fipe_mes_referencia: str | None = None
    fipe_modelo_resumo: str | None = None
    fipe_variantes_retornadas: int | None = Field(
        default=None,
        description="Quantas linhas a BrasilAPI devolveu para o código (ano/combustível).",
    )
    nota: str = Field(
        default=(
            "Simulação stateless: não cria veículo nem lançamentos. "
            "Ajuste inputs para stress test."
        ),
    )
