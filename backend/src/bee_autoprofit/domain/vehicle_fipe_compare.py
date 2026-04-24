"""Comparativo venda / referência FIPE no veículo (J2; só usa dados em cadastro)."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from bee_autoprofit.infrastructure.models.vehicle import Vehicle

_FIPE_POLICY = (
    "A referência FIPE é de mercado; não constitui por si só a única base para preço, "
    "garantia de liquidez ou decisão crítica (PRD)."
)


def fipe_policy_note() -> str:
    return _FIPE_POLICY


@dataclass(frozen=True)
class FipeCompareFields:
    reference_fipe_price: Decimal | None
    fipe_reference_month: str | None
    delta_venda_vs_fipe: Decimal | None
    percent_venda_sobre_fipe: Decimal | None
    fipe_position_label: str | None


def fipe_fields_for_sale(
    total_sale_amount: Decimal,
    vehicle: Vehicle,
) -> FipeCompareFields:
    """
    Deltas apenas quando `reference_fipe_price` do veículo > 0.
    `fipe_position_label` resume venda abaixo/acima/alinhada à ref.
    """
    ref = vehicle.reference_fipe_price
    if ref is None or ref <= 0:
        return FipeCompareFields(
            reference_fipe_price=None,
            fipe_reference_month=vehicle.fipe_reference_month,
            delta_venda_vs_fipe=None,
            percent_venda_sobre_fipe=None,
            fipe_position_label=None,
        )
    r = ref.quantize(Decimal("0.01"))
    tot = total_sale_amount.quantize(Decimal("0.01"))
    delta = (tot - r).quantize(Decimal("0.01"))
    pct: Decimal | None
    if r > 0:
        pct = ((tot - r) / r * Decimal(100)).quantize(Decimal("0.01"))
    else:
        pct = None
    if tot < r:
        pos = "Abaixo da referência"
    elif tot > r:
        pos = "Acima da referência"
    else:
        pos = "Alinhado à referência"
    return FipeCompareFields(
        reference_fipe_price=r,
        fipe_reference_month=vehicle.fipe_reference_month,
        delta_venda_vs_fipe=delta,
        percent_venda_sobre_fipe=pct,
        fipe_position_label=pos,
    )
