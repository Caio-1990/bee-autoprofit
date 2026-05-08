from datetime import date
from decimal import Decimal

import pytest
from pydantic import ValidationError

from bee_autoprofit.api.schemas.finance import (
    FinancialEntryDeleteIn,
    FinancialEntryEditIn,
    FinancialEntrySeriesEditIn,
)


def test_edit_schema_requires_reason() -> None:
    with pytest.raises(ValidationError):
        FinancialEntryEditIn(amount=Decimal("120.00"), transaction_date=date.today())


def test_edit_schema_accepts_core_fields() -> None:
    body = FinancialEntryEditIn(
        description="Descrição ajustada",
        amount=Decimal("150.00"),
        transaction_date=date(2026, 5, 5),
        reason="Correção de lançamento",
    )
    assert body.amount == Decimal("150.00")
    assert body.transaction_date == date(2026, 5, 5)


def test_delete_schema_requires_reason() -> None:
    with pytest.raises(ValidationError):
        FinancialEntryDeleteIn(reason="")


def test_series_edit_schema_requires_reason() -> None:
    with pytest.raises(ValidationError):
        FinancialEntrySeriesEditIn(
            description="Ajuste série",
            amount=Decimal("100.00"),
            transaction_date=date.today(),
            installment_total=6,
            reason="",
        )
