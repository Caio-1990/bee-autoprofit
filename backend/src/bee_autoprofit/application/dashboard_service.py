"""Épico Q — valor agregado do estoque (planejado vs referência FIPE)."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from bee_autoprofit.application import vehicle_cmv_service, vehicle_service
from bee_autoprofit.domain.vehicle_state import VehicleState
from bee_autoprofit.infrastructure.models.user import User
from bee_autoprofit.infrastructure.models.vehicle import Vehicle

_STOCK_STATES = frozenset(
    {
        VehicleState.rascunho.value,
        VehicleState.em_preparacao.value,
        VehicleState.disponivel.value,
    }
)


@dataclass(frozen=True)
class VehicleInventoryBreakdownRow:
    vehicle_id: UUID
    plate: str | None
    brand: str
    model: str
    planned_sale_price: Decimal | None
    fipe_price: Decimal | None
    total_cost: Decimal
    using_cost_as_fallback: bool


@dataclass(frozen=True)
class InventoryValueSummaryData:
    total_planned_value: Decimal
    total_fipe_value: Decimal
    difference: Decimal
    difference_percentage: float | None
    vehicle_count: int
    vehicles_without_planned_price: int
    breakdown: list[VehicleInventoryBreakdownRow]


def aggregate_inventory_value(
    vehicles_in_stock: Sequence[Vehicle],
    cmv_by: Mapping[UUID, Decimal],
    alloc_by: Mapping[UUID, Decimal],
) -> InventoryValueSummaryData:
    breakdown: list[VehicleInventoryBreakdownRow] = []
    total_planned = Decimal("0.00")
    total_fipe = Decimal("0.00")
    n_no_plan = 0

    for v in vehicles_in_stock:
        cmv = cmv_by.get(v.id, Decimal("0.00"))
        alloc = alloc_by.get(v.id, Decimal("0.00")).quantize(Decimal("0.01"))
        total_cost = (cmv + alloc).quantize(Decimal("0.01"))

        using_fallback = v.planned_sale_price is None
        if using_fallback:
            n_no_plan += 1
        eff = (
            Decimal(v.planned_sale_price).quantize(Decimal("0.01"))
            if v.planned_sale_price is not None
            else total_cost
        )
        fipe = (
            Decimal(v.reference_fipe_price).quantize(Decimal("0.01"))
            if v.reference_fipe_price is not None
            else None
        )

        total_planned += eff
        if fipe is not None:
            total_fipe += fipe

        breakdown.append(
            VehicleInventoryBreakdownRow(
                vehicle_id=v.id,
                plate=v.plate,
                brand=v.brand,
                model=v.model,
                planned_sale_price=(
                    Decimal(v.planned_sale_price).quantize(Decimal("0.01"))
                    if v.planned_sale_price is not None
                    else None
                ),
                fipe_price=fipe,
                total_cost=total_cost,
                using_cost_as_fallback=using_fallback,
            )
        )

    breakdown.sort(
        key=lambda r: (r.planned_sale_price or r.total_cost),
        reverse=True,
    )
    difference = (total_planned - total_fipe).quantize(Decimal("0.01"))
    diff_pct: float | None = None
    if total_fipe > 0:
        diff_pct = float((difference / total_fipe * Decimal("100")).quantize(Decimal("0.01")))

    return InventoryValueSummaryData(
        total_planned_value=total_planned.quantize(Decimal("0.01")),
        total_fipe_value=total_fipe.quantize(Decimal("0.01")),
        difference=difference,
        difference_percentage=diff_pct,
        vehicle_count=len(vehicles_in_stock),
        vehicles_without_planned_price=n_no_plan,
        breakdown=breakdown,
    )


async def get_inventory_value_summary(
    session: AsyncSession,
    *,
    user: User,
) -> InventoryValueSummaryData:
    vehicles = await vehicle_service.list_vehicles(session, user=user)
    in_stock = [v for v in vehicles if v.state in _STOCK_STATES]
    if not in_stock:
        return InventoryValueSummaryData(
            total_planned_value=Decimal("0.00"),
            total_fipe_value=Decimal("0.00"),
            difference=Decimal("0.00"),
            difference_percentage=None,
            vehicle_count=0,
            vehicles_without_planned_price=0,
            breakdown=[],
        )
    vids = [v.id for v in in_stock]
    cmv_by = await vehicle_cmv_service.batch_cmv_total(session, user=user, vehicle_ids=vids)
    alloc_by = await vehicle_cmv_service.batch_allocated_total(session, user=user, vehicle_ids=vids)
    return aggregate_inventory_value(in_stock, cmv_by, alloc_by)
