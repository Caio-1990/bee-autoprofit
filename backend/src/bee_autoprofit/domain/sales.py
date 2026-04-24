"""Constantes e regras de domínio para vendas e estornos (Épico H)."""

from __future__ import annotations

from decimal import ROUND_DOWN, Decimal

# Categorização estável em `financial_entries.category` (sem flag is_estornado).
COMISSAO_PCT_VENDA = "comissao_pct_venda"
COMISSAO_PCT_LUCRO = "comissao_pct_lucro"
ESTORNO_VENDA = "estorno_venda"


def split_sale_total_into_installments(total: Decimal, parts: int) -> list[Decimal]:
    """Divide o valor total em `parts` parcelas em centavos; a última absorve o resto."""
    if parts < 2:
        raise ValueError("Número de parcelas deve ser >= 2.")
    unit = (total / Decimal(parts)).quantize(Decimal("0.01"), rounding=ROUND_DOWN)
    out: list[Decimal] = [unit] * (parts - 1)
    rest = (total - sum(out)).quantize(Decimal("0.01"))
    out.append(rest)
    return out
