"""Encaminha consultas FIPE para BrasilAPI ou Parallelum (settings.fipe_provider)."""

from __future__ import annotations

from typing import Any

import httpx

from bee_autoprofit.application.brasilapi_fipe_service import (
    FipeTipoVeiculo,
    get_fipe_marcas,
    get_fipe_preco,
    get_fipe_tabelas,
    get_fipe_veiculos_por_marca,
)
from bee_autoprofit.application.parallelum_fipe_service import (
    parallelum_get_fipe_preco,
    parallelum_get_marcas,
    parallelum_get_tabelas,
    parallelum_get_variantes_por_modelo,
    parallelum_get_veiculos_por_marca,
)
from bee_autoprofit.config import FipeProvider, get_settings


def _use_parallelum() -> bool:
    return get_settings().fipe_provider == FipeProvider.parallelum


async def dispatch_get_fipe_tabelas(client: httpx.AsyncClient) -> list[dict[str, Any]]:
    if _use_parallelum():
        return await parallelum_get_tabelas(client)
    return await get_fipe_tabelas(client)


async def dispatch_get_fipe_marcas(
    client: httpx.AsyncClient,
    tipo_veiculo: FipeTipoVeiculo,
    tabela_referencia: int | None,
) -> list[dict[str, Any]]:
    if _use_parallelum():
        return await parallelum_get_marcas(client, tipo_veiculo, tabela_referencia)
    return await get_fipe_marcas(client, tipo_veiculo, tabela_referencia)


async def dispatch_get_fipe_veiculos_por_marca(
    client: httpx.AsyncClient,
    tipo_veiculo: FipeTipoVeiculo,
    codigo_marca: int,
    tabela_referencia: int | None,
) -> list[dict[str, Any]]:
    if _use_parallelum():
        return await parallelum_get_veiculos_por_marca(
            client, tipo_veiculo, codigo_marca, tabela_referencia
        )
    return await get_fipe_veiculos_por_marca(client, tipo_veiculo, codigo_marca, tabela_referencia)


async def dispatch_get_fipe_preco(
    client: httpx.AsyncClient,
    codigo_fipe: str,
    tabela_referencia: int | None,
) -> list[dict[str, Any]]:
    if _use_parallelum():
        return await parallelum_get_fipe_preco(client, codigo_fipe, tabela_referencia)
    return await get_fipe_preco(client, codigo_fipe, tabela_referencia)


async def dispatch_get_fipe_variantes_por_modelo(
    client: httpx.AsyncClient,
    tipo_veiculo: FipeTipoVeiculo,
    marca_id: int,
    modelo_id: int,
    tabela_referencia: int | None,
) -> list[dict[str, Any]]:
    return await parallelum_get_variantes_por_modelo(
        client, tipo_veiculo, marca_id, modelo_id, tabela_referencia
    )
