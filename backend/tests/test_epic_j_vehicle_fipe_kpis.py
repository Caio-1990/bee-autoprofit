"""Épico J: campos FIPE no veículo e contadores nos KPIs."""

import uuid
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock

import pytest

from bee_autoprofit.application import vehicle_service
from bee_autoprofit.application.vehicle_kpis import aggregate_tenant_kpis
from bee_autoprofit.domain.capabilities import VehicleScope


@pytest.mark.asyncio
async def test_create_vehicle_rejeita_fipe_codigo_invalido() -> None:
    session = AsyncMock()
    user = MagicMock()
    user.tenant_id = uuid.uuid4()
    with pytest.raises(ValueError, match="FIPE"):
        await vehicle_service.create_vehicle(
            session,
            user=user,
            brand="X",
            model="Y",
            model_year=None,
            plate=None,
            purchase_amount=None,
            assigned_user_id=None,
            notes=None,
            fipe_codigo="invalido",
        )


def test_kpis_conta_referencia_fipe_e_codigo() -> None:
    u = MagicMock()
    u.vehicle_scope = VehicleScope.all.value
    u.id = uuid.uuid4()

    v1 = MagicMock()
    v1.id = uuid.uuid4()
    v1.reference_fipe_price = Decimal("50000")
    v1.fipe_codigo = "001004-9"
    v1.stock_start_at = None
    v1.state = "rascunho"

    v2 = MagicMock()
    v2.id = uuid.uuid4()
    v2.reference_fipe_price = None
    v2.fipe_codigo = None
    v2.stock_start_at = None
    v2.state = "rascunho"

    s = aggregate_tenant_kpis([v1, v2], {}, user=u)
    assert s.vehicles_com_referencia_fipe == 1
    assert s.vehicles_com_codigo_fipe == 1
