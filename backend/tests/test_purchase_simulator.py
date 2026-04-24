"""Simulador de compra (Épico I, sem BD)."""

from decimal import Decimal

from bee_autoprofit.domain.purchase_simulator import simulate_purchase


def test_simulacao_lucro_positivo() -> None:
    r = simulate_purchase(
        purchase_amount=Decimal("50000"),
        estimated_additional_costs=Decimal("5000"),
        expected_sale_price=Decimal("70000"),
    )
    assert r.total_estimated_cost == Decimal("55000.00")
    assert r.estimated_gross_profit == Decimal("15000.00")
    assert r.viability == "viavel"
    assert r.margin_percent_on_sale is not None and r.margin_percent_on_sale > Decimal("5")


def test_simulacao_prejuizo() -> None:
    r = simulate_purchase(
        purchase_amount=Decimal("60000"),
        estimated_additional_costs=Decimal("10000"),
        expected_sale_price=Decimal("65000"),
    )
    assert r.viability == "prejuizo_estimado"


def test_simulacao_margem_baixa() -> None:
    r = simulate_purchase(
        purchase_amount=Decimal("10000"),
        estimated_additional_costs=Decimal("0"),
        expected_sale_price=Decimal("10400"),
        low_margin_threshold_percent=Decimal("10"),
    )
    assert r.viability == "margem_baixa"


def test_fipe_opcional() -> None:
    r = simulate_purchase(
        purchase_amount=Decimal("10000"),
        estimated_additional_costs=Decimal("0"),
        expected_sale_price=Decimal("15000"),
        reference_fipe_price=Decimal("14000"),
    )
    assert r.fipe_delta_vs_expected_sale == Decimal("1000.00")
    assert r.fipe_comparison_note is not None
