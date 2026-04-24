"""Domínio J2 — comparação venda vs referência FIPE no veículo."""

from decimal import Decimal

from bee_autoprofit.domain.vehicle_fipe_compare import fipe_fields_for_sale, fipe_policy_note
from bee_autoprofit.infrastructure.models.vehicle import Vehicle


def test_fipe_policy_note_not_empty() -> None:
    assert "FIPE" in fipe_policy_note()
    assert "PRD" in fipe_policy_note()


def test_fipe_fields_without_reference() -> None:
    v = Vehicle()
    v.reference_fipe_price = None
    f = fipe_fields_for_sale(Decimal("20000"), v)
    assert f.reference_fipe_price is None
    assert f.delta_venda_vs_fipe is None
    assert f.fipe_position_label is None


def test_fipe_fields_with_reference() -> None:
    v = Vehicle()
    v.reference_fipe_price = Decimal("10000.00")
    v.fipe_reference_month = "abr/2026"
    f = fipe_fields_for_sale(Decimal("9000"), v)
    assert f.delta_venda_vs_fipe == Decimal("-1000.00")
    assert f.fipe_position_label == "Abaixo da referência"
    assert f.percent_venda_sobre_fipe is not None
    assert abs(float(f.percent_venda_sobre_fipe) - (-10.0)) < 0.01
