"""Schemas de funcionário e comissão."""

from decimal import Decimal

import pytest
from pydantic import ValidationError

from bee_autoprofit.api.schemas.employee import SalespersonConfigCreate


def test_salesperson_percentage_exige_taxa() -> None:
    with pytest.raises(ValidationError):
        SalespersonConfigCreate(commission_type="percentage", commission_rate=None)


def test_salesperson_hybrid_exige_ambos() -> None:
    with pytest.raises(ValidationError):
        SalespersonConfigCreate(
            commission_type="hybrid",
            commission_rate=Decimal("5"),
            commission_fixed_value=None,
        )

    m = SalespersonConfigCreate(
        commission_type="hybrid",
        commission_rate=Decimal("5"),
        commission_fixed_value=Decimal("100"),
    )
    assert m.commission_fixed_value == Decimal("100")
