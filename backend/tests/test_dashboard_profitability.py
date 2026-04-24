"""Épico K1 — listagem de rentabilidade (venda − CMV) por competência de venda."""

from datetime import date
from decimal import Decimal
from types import SimpleNamespace
from uuid import uuid4

import pytest
from bee_autoprofit.api.schemas.dashboard import VehicleProfitabilityListOut, VehicleProfitabilityRowOut
from bee_autoprofit.application.dashboard_profitability_service import (
    ProfitabilitySort,
    _apply_sort,
    _margin_pct,
    list_sold_profitability,
    SoldVehicleProfitRow,
)
from bee_autoprofit.infrastructure.models.user import User
from bee_autoprofit.infrastructure.models.vehicle import Vehicle


def test_margin_pct_zero_sale() -> None:
    assert _margin_pct(Decimal("0"), Decimal("0")) is None
    assert _margin_pct(Decimal("0"), Decimal("10")) is None


def test_apply_sort_profit() -> None:
    d0 = date(2026, 1, 1)
    a = SoldVehicleProfitRow(
        sale_id=uuid4(),
        vehicle_id=uuid4(),
        brand="A",
        model="X",
        model_year=2020,
        plate="ABC1",
        sale_competence_date=d0,
        total_sale_amount=Decimal("10000"),
        cmv_total=Decimal("8000"),
        gross_profit=Decimal("2000"),
        margin_percent_on_sale=Decimal("20"),
        stock_seconds=100.0,
        reference_fipe_price=None,
        fipe_reference_month=None,
        delta_venda_vs_fipe=None,
        percent_venda_sobre_fipe=None,
        fipe_position_label=None,
    )
    b = SoldVehicleProfitRow(
        sale_id=uuid4(),
        vehicle_id=uuid4(),
        brand="B",
        model="Y",
        model_year=2020,
        plate="ABC2",
        sale_competence_date=d0,
        total_sale_amount=Decimal("10000"),
        cmv_total=Decimal("5000"),
        gross_profit=Decimal("5000"),
        margin_percent_on_sale=Decimal("50"),
        stock_seconds=200.0,
        reference_fipe_price=None,
        fipe_reference_month=None,
        delta_venda_vs_fipe=None,
        percent_venda_sobre_fipe=None,
        fipe_position_label=None,
    )
    s = _apply_sort([a, b], ProfitabilitySort.profit_desc)
    assert s[0].gross_profit == Decimal("5000")
    s2 = _apply_sort([a, b], ProfitabilitySort.profit_asc)
    assert s2[0].gross_profit == Decimal("2000")


def test_profitability_schema() -> None:
    sid = uuid4()
    vid = uuid4()
    o = VehicleProfitabilityListOut(
        date_from=date(2026, 1, 1),
        date_to=date(2026, 1, 31),
        sort=ProfitabilitySort.profit_desc.value,
        rows=[
            VehicleProfitabilityRowOut(
                sale_id=sid,
                vehicle_id=vid,
                brand="Fiat",
                model="Uno",
                model_year=2018,
                plate="X",
                sale_competence_date=date(2026, 1, 15),
                total_sale_amount=Decimal("20000"),
                cmv_total=Decimal("15000"),
                gross_profit=Decimal("5000"),
                margin_percent_on_sale=Decimal("25"),
                stock_seconds=3600.0,
                reference_fipe_price=Decimal("40000"),
                fipe_reference_month="mar/26",
                delta_venda_vs_fipe=Decimal("-20000"),
                percent_venda_sobre_fipe=Decimal("-50"),
                fipe_position_label="Abaixo da referência",
            )
        ],
    )
    raw = o.model_dump(mode="json")
    o2 = VehicleProfitabilityListOut.model_validate(raw)
    assert o2.rows[0].gross_profit == Decimal("5000")


@pytest.mark.asyncio
async def test_list_sold_profitability_empty() -> None:
    """Sessão sem tabelas: não há vendas; pode falhar a query — usar mock de sessão mínima."""

    # Evitar dependência de SQLAlchemy async completa: a função usa `session.execute`.
    # Integração fica a cargo do stack de teste existente; aqui testamos o ramo mínimo com stub.
    class Sess:
        async def execute(self, _q: object) -> SimpleNamespace:  # noqa: ANN001
            return SimpleNamespace(all=lambda: [])

    u = User()
    u.tenant_id = uuid4()
    u.vehicle_scope = "all"  # VehicleScope
    u.id = uuid4()

    rows = await list_sold_profitability(
        Sess(),  # type: ignore[arg-type]
        user=u,
        date_from=date(2026, 1, 1),
        date_to=date(2026, 1, 31),
        sort=ProfitabilitySort.profit_desc,
    )
    assert rows == []


def test_visible_vehicle_mirrors_vehicle() -> None:
    from bee_autoprofit.domain.capabilities import VehicleScope
    from bee_autoprofit.domain.vehicle_state import VehicleState
    from bee_autoprofit.application.dashboard_profitability_service import _visible_vehicle

    uid = uuid4()
    owner = User()
    owner.vehicle_scope = VehicleScope.assigned.value
    owner.id = uid

    v1 = Vehicle()
    v1.assigned_user_id = uid
    v1.tenant_id = uuid4()
    v1.brand = ""
    v1.model = ""
    v1.state = VehicleState.rascunho.value
    assert _visible_vehicle(owner, v1) is True

    v2 = Vehicle()
    v2.assigned_user_id = None
    v2.tenant_id = v1.tenant_id
    v2.brand = ""
    v2.model = ""
    v2.state = VehicleState.rascunho.value
    assert _visible_vehicle(owner, v2) is False
