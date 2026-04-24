"""Regras de custos diretos no veículo / CMV (Épico F)."""

from __future__ import annotations

from uuid import UUID

from bee_autoprofit.domain.finance import FinancialEntryType


def validate_vehicle_cost_category_binding(
    *,
    tipo: str,
    vehicle_id: UUID | None,
    vehicle_cost_category_id: UUID | None,
    sale_id: UUID | None = None,
) -> None:
    """Despesa com veículo exige categoria CMV, exceto lançamentos ligados a venda (comissão/estorno)."""
    is_vehicle_direct_cost = tipo == FinancialEntryType.despesa.value and vehicle_id is not None
    if is_vehicle_direct_cost:
        if vehicle_cost_category_id is None and sale_id is None:
            raise ValueError("Despesas de custo no veículo exigem uma categoria de custo (CMV).")
        if vehicle_cost_category_id is not None and sale_id is not None:
            raise ValueError("Não combine categoria CMV com lançamento ligado a venda (comissão/estorno).")
        return
    if vehicle_cost_category_id is not None:
        raise ValueError("Categoria de custo só se aplica a despesas com veículo associado.")
