"""Simulador com resolução FIPE via cliente HTTP mockado (sem BD)."""

from __future__ import annotations

import os
import uuid
from decimal import Decimal
from types import SimpleNamespace

import httpx
import pytest
from httpx import ASGITransport, AsyncClient

from bee_autoprofit.api.deps import get_brasilapi_client, get_current_user
from bee_autoprofit.config import get_settings
from bee_autoprofit.main import create_app


async def _fake_user() -> SimpleNamespace:
    return SimpleNamespace(
        id=uuid.uuid4(),
        tenant_id=uuid.uuid4(),
        email="admin@test.local",
        password_hash="x",
        role="admin",
        vehicle_scope="all",
        permission_overrides=None,
        is_active=True,
    )


def _fipe_mock_client() -> httpx.AsyncClient:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/api/fipe/preco/v1/001004-9":
            return httpx.Response(
                200,
                json=[
                    {
                        "valor": "R$ 20.000,00",
                        "marca": "Fiat",
                        "modelo": "Palio X",
                        "anoModelo": 2001,
                        "codigoFipe": "001004-9",
                        "mesReferencia": "abril/2026",
                    }
                ],
            )
        return httpx.Response(404, text="unexpected path")

    return httpx.AsyncClient(
        transport=httpx.MockTransport(handler),
        base_url="https://brasilapi.com.br",
    )


@pytest.mark.asyncio
async def test_post_simulator_com_fipe_codigo_resolve_preco() -> None:
    os.environ["FIPE_PROVIDER"] = "brasilapi"
    get_settings.cache_clear()
    app = create_app()
    mc = _fipe_mock_client()
    app.dependency_overrides[get_brasilapi_client] = lambda: mc
    app.dependency_overrides[get_current_user] = _fake_user
    transport = ASGITransport(app=app)
    try:
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            r = await client.post(
                "/api/v1/simulator/purchase",
                headers={"Authorization": "Bearer ignored"},
                json={
                    "purchase_amount": "10000",
                    "estimated_additional_costs": "0",
                    "expected_sale_price": "25000",
                    "fipe_codigo": "001004-9",
                },
            )
    finally:
        app.dependency_overrides.clear()
        await mc.aclose()
        os.environ.pop("FIPE_PROVIDER", None)
        get_settings.cache_clear()

    assert r.status_code == 200, r.text
    body = r.json()
    assert body["fipe_resolvido_via_brasilapi"] is True
    assert body["fipe_codigo_consultado"] == "001004-9"
    assert body["fipe_variantes_retornadas"] == 1
    assert body["fipe_delta_vs_expected_sale"] is not None
    assert Decimal(body["fipe_delta_vs_expected_sale"]) == Decimal("5000.00")
