"""Simulação pré-compra (Épico I) — cálculos puros, sem persistência."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class PurchaseSimulationResult:
    total_estimated_cost: Decimal
    expected_sale_price: Decimal
    estimated_gross_profit: Decimal
    margin_percent_on_sale: Decimal | None
    roi_percent_on_invested: Decimal | None
    viability: str
    margin_note: str
    fipe_delta_vs_expected_sale: Decimal | None
    fipe_comparison_note: str | None


def _safe_pct(numerator: Decimal, denominator: Decimal) -> Decimal | None:
    if denominator <= 0:
        return None
    return (numerator / denominator * Decimal(100)).quantize(Decimal("0.01"))


def simulate_purchase(
    *,
    purchase_amount: Decimal,
    estimated_additional_costs: Decimal,
    expected_sale_price: Decimal,
    reference_fipe_price: Decimal | None = None,
    low_margin_threshold_percent: Decimal = Decimal("5"),
) -> PurchaseSimulationResult:
    """
    Custos totais estimados = compra + custos adicionais (diretos, preparação, parcela de loja em valor fixo, etc.).
    Lucro bruto estimado = preço de venda esperado − custos totais.
    Margem % = lucro / preço de venda. ROI % = lucro / custos totais.
    """
    purchase_amount = Decimal(purchase_amount)
    estimated_additional_costs = Decimal(estimated_additional_costs)
    expected_sale_price = Decimal(expected_sale_price)

    total_cost = purchase_amount + estimated_additional_costs
    profit = expected_sale_price - total_cost
    margin_pct = _safe_pct(profit, expected_sale_price)
    roi_pct = _safe_pct(profit, total_cost)

    if profit < 0:
        viability = "prejuizo_estimado"
        margin_note = "Lucro bruto estimado negativo face aos custos assumidos."
    elif margin_pct is not None and margin_pct < low_margin_threshold_percent:
        viability = "margem_baixa"
        margin_note = (
            f"Margem sobre o preço de venda abaixo de {low_margin_threshold_percent}% "
            "(limiar configurável no domínio)."
        )
    else:
        viability = "viavel"
        margin_note = "Indicador simplificado com base em custos e preço indicados (não substitui análise operacional)."

    fipe_delta: Decimal | None = None
    fipe_note: str | None = None
    if reference_fipe_price is not None:
        fp = Decimal(reference_fipe_price)
        fipe_delta = (expected_sale_price - fp).quantize(Decimal("0.01"))
        fipe_note = (
            "FIPE é apenas referência de mercado; não deve ser a única base para decisão crítica (PRD)."
        )

    return PurchaseSimulationResult(
        total_estimated_cost=total_cost.quantize(Decimal("0.01")),
        expected_sale_price=expected_sale_price.quantize(Decimal("0.01")),
        estimated_gross_profit=profit.quantize(Decimal("0.01")),
        margin_percent_on_sale=margin_pct,
        roi_percent_on_invested=roi_pct,
        viability=viability,
        margin_note=margin_note,
        fipe_delta_vs_expected_sale=fipe_delta,
        fipe_comparison_note=fipe_note,
    )
