"""Cálculo de comissão por vendedor (snapshot na venda — Épico S)."""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

from bee_autoprofit.domain.employee_types import CommissionType


def calculate_salesperson_commission_amount(
    sale_total: Decimal,
    *,
    commission_type: str,
    commission_rate: Decimal | None,
    commission_fixed_value: Decimal | None,
) -> Decimal:
    """Devolve o valor da comissão em R$ (2 casas, meia-para-cima)."""
    ct = CommissionType(commission_type)
    if ct == CommissionType.percentage:
        r = commission_rate if commission_rate is not None else Decimal("0")
        raw = sale_total * (r / Decimal("100"))
    elif ct == CommissionType.fixed_value:
        raw = commission_fixed_value if commission_fixed_value is not None else Decimal("0")
    else:  # hybrid
        r = commission_rate if commission_rate is not None else Decimal("0")
        fx = commission_fixed_value if commission_fixed_value is not None else Decimal("0")
        raw = sale_total * (r / Decimal("100")) + fx
    return raw.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
