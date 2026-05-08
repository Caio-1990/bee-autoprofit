"""Epico P: campo planned_sale_price no veiculo."""

import uuid
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock

import pytest

from bee_autoprofit.api.schemas.vehicles import VehicleCreate
from bee_autoprofit.application import vehicle_service


def test_vehicle_create_schema_accepta_planned_sale_price() -> None:
    m = VehicleCreate(
        brand="A",
        model="B",
        planned_sale_price=Decimal("50000.00"),
    )
    assert m.planned_sale_price == Decimal("50000.00")


def test_vehicle_create_schema_planned_sale_price_opcional() -> None:
    m = VehicleCreate(brand="A", model="B")
    assert m.planned_sale_price is None


@pytest.mark.asyncio
async def test_create_vehicle_grava_planned_sale_price() -> None:
    session = AsyncMock()
    user = MagicMock()
    user.tenant_id = uuid.uuid4()
    added: list = []

    def capture_add(obj: object) -> None:
        added.append(obj)

    session.add = capture_add
    await vehicle_service.create_vehicle(
        session,
        user=user,
        brand="Toyota",
        model="Corolla",
        model_year=2022,
        plate=None,
        purchase_amount=Decimal("40000.00"),
        planned_sale_price=Decimal("50000.00"),
        assigned_user_id=None,
        notes=None,
    )
    assert len(added) == 1
    v = added[0]
    assert v.planned_sale_price == Decimal("50000.00")


@pytest.mark.asyncio
async def test_update_vehicle_fields_planejado_para_null() -> None:
    session = AsyncMock()
    user = MagicMock()
    user.tenant_id = uuid.uuid4()
    v = MagicMock()
    v.planned_sale_price = Decimal("1000.00")
    out = await vehicle_service.update_vehicle_fields(
        session,
        vehicle=v,
        user=user,
        patch={"planned_sale_price": None},
    )
    assert out.planned_sale_price is None
