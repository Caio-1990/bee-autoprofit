"""Cliente de alto nível para endpoints FIPE da BrasilAPI."""

from __future__ import annotations

from decimal import Decimal
from typing import Any, Literal

import httpx

from bee_autoprofit.application.brasil_money import parse_brl_string_to_decimal

FipeTipoVeiculo = Literal["carros", "motos", "caminhoes"]


class BrasilApiFipeError(Exception):
    """Erro ao consultar a BrasilAPI / FIPE."""

    def __init__(self, status_code: int, message: str) -> None:
        self.status_code = status_code
        self.message = message
        super().__init__(message)


def _detail_from_response(response: httpx.Response) -> str:
    try:
        data = response.json()
        if isinstance(data, dict):
            for key in ("message", "detail", "error"):
                if key in data and data[key]:
                    return str(data[key])
    except Exception:
        pass
    text = response.text.strip()
    return text[:500] if text else response.reason_phrase


# Quando a BrasilAPI devolve 5xx, o corpo costuma ser um AxiosError: o *upstream* FIPE recusou (403).
_FIPE_UPSTREAM_BLOCKED_MARKERS = (
    "status code 403",
    "veiculos.fipe.org.br",
    "consultartabeladereferencia",
)

MSG_FIPE_UPSTREAM_INDISPONIVEL = (
    "O catálogo FIPE (via BrasilAPI) está indisponível: o site oficial da FIPE recusou a ligação "
    "(bloqueio temporário comum). Preencha código e valor de referência manualmente na ficha, ou "
    "tente o assistente mais tarde."
)


def _is_upstream_fipe_refused(response: httpx.Response, detail: str) -> bool:
    d = detail.casefold()
    if response.status_code == 403:
        return True
    if response.status_code < 500:
        return False
    return any(m in d for m in _FIPE_UPSTREAM_BLOCKED_MARKERS)


def _raise_for_status(response: httpx.Response) -> None:
    if response.is_success:
        return
    detail = _detail_from_response(response)
    if response.status_code == 400:
        raise BrasilApiFipeError(400, detail)
    if _is_upstream_fipe_refused(response, detail):
        raise BrasilApiFipeError(503, MSG_FIPE_UPSTREAM_INDISPONIVEL)
    msg = f"BrasilAPI / FIPE indisponível ({response.status_code}): {detail}"
    raise BrasilApiFipeError(502, msg)


async def get_fipe_tabelas(client: httpx.AsyncClient) -> list[dict[str, Any]]:
    r = await client.get("/api/fipe/tabelas/v1")
    _raise_for_status(r)
    data = r.json()
    if not isinstance(data, list):
        raise BrasilApiFipeError(502, "Resposta inválida da BrasilAPI (tabelas FIPE)")
    return data


async def get_latest_fipe_reference_table_code(client: httpx.AsyncClient) -> int:
    rows = await get_fipe_tabelas(client)
    if not rows or "codigo" not in rows[0]:
        raise BrasilApiFipeError(502, "Não foi possível obter a tabela FIPE de referência atual")
    return int(rows[0]["codigo"])


async def get_fipe_marcas(
    client: httpx.AsyncClient,
    tipo_veiculo: FipeTipoVeiculo,
    tabela_referencia: int | None,
) -> list[dict[str, Any]]:
    tabela = (
        tabela_referencia
        if tabela_referencia is not None
        else await get_latest_fipe_reference_table_code(client)
    )
    r = await client.get(
        f"/api/fipe/marcas/v1/{tipo_veiculo}",
        params={"tabela_referencia": tabela},
    )
    _raise_for_status(r)
    data = r.json()
    if not isinstance(data, list):
        raise BrasilApiFipeError(502, "Resposta inválida da BrasilAPI (marcas)")
    return data


async def get_fipe_veiculos_por_marca(
    client: httpx.AsyncClient,
    tipo_veiculo: FipeTipoVeiculo,
    codigo_marca: int,
    tabela_referencia: int | None,
) -> list[dict[str, Any]]:
    tabela = (
        tabela_referencia
        if tabela_referencia is not None
        else await get_latest_fipe_reference_table_code(client)
    )
    r = await client.get(
        f"/api/fipe/veiculos/v1/{tipo_veiculo}/{codigo_marca}",
        params={"tabela_referencia": tabela},
    )
    _raise_for_status(r)
    data = r.json()
    if not isinstance(data, list):
        raise BrasilApiFipeError(502, "Resposta inválida da BrasilAPI (veículos)")
    return data


async def get_fipe_preco(
    client: httpx.AsyncClient,
    codigo_fipe: str,
    tabela_referencia: int | None,
) -> list[dict[str, Any]]:
    params: dict[str, int] = {}
    if tabela_referencia is not None:
        params["tabela_referencia"] = tabela_referencia
    r = await client.get(f"/api/fipe/preco/v1/{codigo_fipe}", params=params or None)
    _raise_for_status(r)
    data = r.json()
    if not isinstance(data, list):
        raise BrasilApiFipeError(502, "Resposta inválida da BrasilAPI (preço)")
    if len(data) == 0:
        raise BrasilApiFipeError(404, "Nenhum preço FIPE encontrado para este código")
    return data


def primeira_linha_para_referencia_simulador(
    rows: list[dict[str, Any]],
) -> tuple[Decimal, dict[str, Any]]:
    """
    Usa a primeira linha devolvida pela BrasilAPI como referência de preço.
    A API pode devolver várias variantes (ano/combustível); a UI pode consultar
    ``GET /fipe/preco/...`` e escolher outra antes de enviar ``reference_fipe_price``.
    """
    row = rows[0]
    try:
        raw_valor = str(row["valor"])
    except (KeyError, TypeError) as e:
        raise BrasilApiFipeError(502, "Resposta FIPE sem campo 'valor'") from e
    try:
        price = parse_brl_string_to_decimal(raw_valor)
    except ValueError as e:
        raise BrasilApiFipeError(502, str(e)) from e
    return price, row
