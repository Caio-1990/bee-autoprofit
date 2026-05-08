"""Cálculo de comissão por vendedor (Épico S)."""

from decimal import Decimal

import pytest

from bee_autoprofit.domain.salesperson_commission_calc import calculate_salesperson_commission_amount


@pytest.mark.parametrize(
    ("total", "ctype", "rate", "fixed", "expected"),
    [
        (Decimal("50000"), "percentage", Decimal("5"), None, Decimal("2500.00")),
        (Decimal("50000"), "fixed_value", None, Decimal("800"), Decimal("800.00")),
        (
            Decimal("50000"),
            "hybrid",
            Decimal("2"),
            Decimal("500"),
            Decimal("1500.00"),
        ),
    ],
)
def test_calculate_commission(
    total: Decimal,
    ctype: str,
    rate: Decimal | None,
    fixed: Decimal | None,
    expected: Decimal,
) -> None:
    assert (
        calculate_salesperson_commission_amount(
            total,
            commission_type=ctype,
            commission_rate=rate,
            commission_fixed_value=fixed,
        )
        == expected
    )
