from decimal import Decimal

import pytest

from bee_autoprofit.application.brasil_money import parse_brl_string_to_decimal


def test_parse_brl_com_prefixo() -> None:
    assert parse_brl_string_to_decimal("R$ 6.022,00") == Decimal("6022.00")


def test_parse_brl_sem_prefixo() -> None:
    assert parse_brl_string_to_decimal("10,50") == Decimal("10.50")


def test_parse_brl_invalido() -> None:
    with pytest.raises(ValueError):
        parse_brl_string_to_decimal("n/d")
