from decimal import Decimal

import httpx
import pytest

from bee_autoprofit.application.brasilapi_fipe_service import (
    MSG_FIPE_UPSTREAM_INDISPONIVEL,
    BrasilApiFipeError,
    get_fipe_marcas,
    get_fipe_preco,
    get_fipe_tabelas,
    get_latest_fipe_reference_table_code,
    primeira_linha_para_referencia_simulador,
)


def _mock_transport() -> httpx.MockTransport:
    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path == "/api/fipe/tabelas/v1":
            return httpx.Response(200, json=[{"codigo": 300, "mes": "abril/2026 "}])
        if path == "/api/fipe/marcas/v1/carros":
            assert request.url.params.get("tabela_referencia") == "300"
            return httpx.Response(200, json=[{"nome": "Fiat", "valor": "21"}])
        if path == "/api/fipe/preco/v1/001004-9":
            return httpx.Response(
                200,
                json=[
                    {
                        "valor": "R$ 15.000,00",
                        "marca": "Fiat",
                        "modelo": "Palio",
                        "anoModelo": 2000,
                        "codigoFipe": "001004-9",
                        "mesReferencia": "abril de 2026 ",
                    }
                ],
            )
        return httpx.Response(404, text="not found")

    return httpx.MockTransport(handler)


@pytest.mark.asyncio
async def test_get_latest_table_code() -> None:
    async with httpx.AsyncClient(
        transport=_mock_transport(),
        base_url="https://brasilapi.com.br",
    ) as client:
        assert await get_latest_fipe_reference_table_code(client) == 300


@pytest.mark.asyncio
async def test_get_fipe_marcas_sem_tabela_resolve_automaticamente() -> None:
    async with httpx.AsyncClient(
        transport=_mock_transport(),
        base_url="https://brasilapi.com.br",
    ) as client:
        rows = await get_fipe_marcas(client, "carros", None)
    assert rows == [{"nome": "Fiat", "valor": "21"}]


@pytest.mark.asyncio
async def test_get_fipe_preco_e_primeira_linha() -> None:
    async with httpx.AsyncClient(
        transport=_mock_transport(),
        base_url="https://brasilapi.com.br",
    ) as client:
        rows = await get_fipe_preco(client, "001004-9", None)
    price, row = primeira_linha_para_referencia_simulador(rows)
    assert price == Decimal("15000.00")
    assert row["modelo"] == "Palio"


@pytest.mark.asyncio
async def test_brasilapi_erro_400() -> None:
    async with httpx.AsyncClient(
        transport=httpx.MockTransport(
            lambda r: httpx.Response(400, json={"message": "Tabela de referência inválida"})
        ),
        base_url="https://brasilapi.com.br",
    ) as client:
        with pytest.raises(BrasilApiFipeError) as ei:
            await get_fipe_preco(client, "001004-9", 999)
    assert ei.value.status_code == 400


@pytest.mark.asyncio
async def test_brasilapi_500_corpo_axios_403_mapeia_para_503_amigavel() -> None:
    """Espelha falhas reais: BrasilAPI devolve 500 quando fipe.org devolve 403 ao *server* dela."""
    body = {
        "message": "Request failed with status code 403",
        "name": "AxiosError",
        "config": {"url": "https://veiculos.fipe.org.br/api/veiculos/ConsultarTabelaDeReferencia"},
    }
    async with httpx.AsyncClient(
        transport=httpx.MockTransport(lambda r: httpx.Response(500, json=body)),
        base_url="https://brasilapi.com.br",
    ) as client:
        with pytest.raises(BrasilApiFipeError) as ei:
            await get_fipe_tabelas(client)
    assert ei.value.status_code == 503
    assert ei.value.message == MSG_FIPE_UPSTREAM_INDISPONIVEL
