"""Dispatch FIPE → Parallelum com cliente HTTP mockado."""

from __future__ import annotations

import os

import httpx
import pytest

from bee_autoprofit.application.fipe_dispatch import dispatch_get_fipe_preco, dispatch_get_fipe_tabelas
from bee_autoprofit.config import get_settings


def _pm_mock_transport() -> httpx.MockTransport:
    def handler(request: httpx.Request) -> httpx.Response:
        p = request.url.path
        if p.endswith("/references"):
            return httpx.Response(200, json=[{"code": "332", "month": "abril/2026"}])
        if p.endswith("/cars/001004-9/years"):
            return httpx.Response(200, json=[{"code": "2000-1", "name": "2000 Gasolina"}])
        if p.endswith("/cars/001004-9/years/2000-1"):
            return httpx.Response(
                200,
                json={
                    "vehicleType": 1,
                    "price": "R$ 9.000,00",
                    "brand": "Fiat",
                    "model": "Palio X",
                    "modelYear": 2000,
                    "fuel": "Gasolina",
                    "codeFipe": "001004-9",
                    "referenceMonth": "abril de 2026",
                    "fuelAcronym": "G",
                },
            )
        return httpx.Response(404, json={"message": f"unexpected path {p}"})

    return httpx.MockTransport(handler)


@pytest.mark.asyncio
async def test_dispatch_parallelum_preco_por_codigo() -> None:
    os.environ["FIPE_PROVIDER"] = "parallelum"
    get_settings.cache_clear()
    try:
        async with httpx.AsyncClient(
            transport=_pm_mock_transport(),
            base_url="https://fipe.parallelum.com.br/api/v2/",
        ) as client:
            rows = await dispatch_get_fipe_preco(client, "001004-9", 332)
        assert len(rows) == 1
        assert rows[0]["codigoFipe"] == "001004-9"
        assert rows[0]["valor"] == "R$ 9.000,00"
        assert rows[0]["marca"] == "Fiat"
    finally:
        os.environ.pop("FIPE_PROVIDER", None)
        get_settings.cache_clear()


@pytest.mark.asyncio
async def test_dispatch_parallelum_tabelas() -> None:
    os.environ["FIPE_PROVIDER"] = "parallelum"
    get_settings.cache_clear()
    try:
        async with httpx.AsyncClient(
            transport=_pm_mock_transport(),
            base_url="https://fipe.parallelum.com.br/api/v2/",
        ) as client:
            tabs = await dispatch_get_fipe_tabelas(client)
        assert tabs[0]["codigo"] == 332
        assert "2026" in tabs[0]["mes"]
    finally:
        os.environ.pop("FIPE_PROVIDER", None)
        get_settings.cache_clear()
