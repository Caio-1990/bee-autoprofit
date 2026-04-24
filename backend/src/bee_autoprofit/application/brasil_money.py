"""Parsing de valores monetários no formato brasileiro (FIPE / BrasilAPI)."""

from __future__ import annotations

from decimal import Decimal, InvalidOperation


def parse_brl_string_to_decimal(value: str) -> Decimal:
    """
    Converte strings como ``R$ 6.022,00`` ou ``6.022,00`` para ``Decimal``.
    """
    t = value.strip()
    if t.upper().startswith("R$"):
        t = t[2:].strip()
    t = t.replace(".", "").replace(",", ".")
    try:
        return Decimal(t).quantize(Decimal("0.01"))
    except InvalidOperation as e:
        msg = f"Valor monetário inválido: {value!r}"
        raise ValueError(msg) from e
