"""Épico Q — agregação de valor de stock."""

from decimal import Decimal
from types import SimpleNamespace
from uuid import uuid4

from bee_autoprofit.api.schemas.dashboard import InventoryValueSummaryOut, VehicleInventoryItemOut
from bee_autoprofit.application.dashboard_service import aggregate_inventory_value


def _v(
    *,
    planned: Decimal | None,
    fipe: Decimal | None,
    cmv: Decimal,
    alloc: Decimal = Decimal("0"),
) -> tuple[SimpleNamespace, dict, dict]:
    vid = uuid4()
    ve = SimpleNamespace(
        id=vid,
        plate="ABC1",
        brand="Toyota",
        model="Corolla",
        planned_sale_price=planned,
        reference_fipe_price=fipe,
    )
    return ve, {vid: cmv}, {vid: alloc}


def test_aggregate_soma_planejado_e_fipe() -> None:
    a, cmv_a, al_a = _v(
        planned=Decimal("80000"),
        fipe=Decimal("75000"),
        cmv=Decimal("70000"),
    )
    b, cmv_b, al_b = _v(
        planned=None,
        fipe=Decimal("90000"),
        cmv=Decimal("85000"),
    )
    cmv = {**cmv_a, **cmv_b}
    alloc = {**al_a, **al_b}
    s = aggregate_inventory_value([a, b], cmv, alloc)
    assert s.vehicle_count == 2
    assert s.vehicles_without_planned_price == 1
    assert s.total_planned_value == Decimal("165000.00")
    assert s.total_fipe_value == Decimal("165000.00")
    assert s.difference == Decimal("0.00")
    assert s.difference_percentage == 0.0


def test_aggregate_fipe_null_nao_entra_na_soma_fipe() -> None:
    a, cmv_a, al_a = _v(
        planned=Decimal("50000"),
        fipe=None,
        cmv=Decimal("40000"),
    )
    s = aggregate_inventory_value([a], cmv_a, al_a)
    assert s.total_fipe_value == Decimal("0.00")
    assert s.total_planned_value == Decimal("50000.00")
    assert s.difference == Decimal("50000.00")
    assert s.difference_percentage is None


def test_aggregate_percentual_sobre_fipe() -> None:
    a, cmv_a, al_a = _v(
        planned=Decimal("108000"),
        fipe=Decimal("100000"),
        cmv=Decimal("90000"),
    )
    s = aggregate_inventory_value([a], cmv_a, al_a)
    assert s.difference == Decimal("8000.00")
    assert s.difference_percentage == 8.0


def test_inventory_value_schema_roundtrip() -> None:
    vid = uuid4()
    o = InventoryValueSummaryOut(
        total_planned_value=Decimal("100"),
        total_fipe_value=Decimal("80"),
        difference=Decimal("20"),
        difference_percentage=25.0,
        vehicle_count=1,
        vehicles_without_planned_price=0,
        breakdown=[
            VehicleInventoryItemOut(
                vehicle_id=vid,
                plate="X",
                brand="A",
                model="B",
                planned_sale_price=Decimal("100"),
                fipe_price=Decimal("80"),
                total_cost=Decimal("50"),
                using_cost_as_fallback=False,
            )
        ],
    )
    raw = o.model_dump(mode="json")
    o2 = InventoryValueSummaryOut.model_validate(raw)
    assert o2.vehicle_count == 1
