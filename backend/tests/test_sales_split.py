"""Divisão de valor de venda em parcelas (domínio)."""

from decimal import Decimal

import pytest

from bee_autoprofit.domain.sales import split_sale_total_into_installments


def test_split_two_parts() -> None:
    parts = split_sale_total_into_installments(Decimal("100.00"), 2)
    assert len(parts) == 2
    assert sum(parts) == Decimal("100.00")


def test_split_three_with_remainder() -> None:
    parts = split_sale_total_into_installments(Decimal("100.00"), 3)
    assert len(parts) == 3
    assert sum(parts) == Decimal("100.00")


def test_split_rejects_single() -> None:
    with pytest.raises(ValueError):
        split_sale_total_into_installments(Decimal("50"), 1)
