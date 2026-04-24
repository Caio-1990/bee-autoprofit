"""Schemas de abertura de caixa diário."""

from datetime import date
from decimal import Decimal

import pytest
from pydantic import ValidationError

from bee_autoprofit.api.schemas.cash_day import DailyCashSessionOpenBody


def test_open_body_defaults() -> None:
    b = DailyCashSessionOpenBody(business_date=date(2026, 4, 22))
    assert b.opening_balance == Decimal("0")


def test_open_body_negative_opening_rejected() -> None:
    with pytest.raises(ValidationError):
        DailyCashSessionOpenBody(
            business_date=date(2026, 4, 22),
            opening_balance=Decimal("-1"),
        )
