"""Consultas FIPE com cache opcional (Épico J1)."""

from __future__ import annotations

from typing import Any

import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from bee_autoprofit.application import fipe_cache_repository
from bee_autoprofit.application.brasilapi_fipe_service import FipeTipoVeiculo
from bee_autoprofit.application.fipe_dispatch import (
    dispatch_get_fipe_marcas,
    dispatch_get_fipe_preco,
    dispatch_get_fipe_tabelas,
    dispatch_get_fipe_variantes_por_modelo,
    dispatch_get_fipe_veiculos_por_marca,
)
from bee_autoprofit.config import FipeProvider, get_settings


def _use_cache(session: AsyncSession | None, no_cache: bool) -> bool:
    if session is None or no_cache:
        return False
    return get_settings().fipe_cache_ttl_seconds > 0


def _ttl() -> int:
    return get_settings().fipe_cache_ttl_seconds


def _cache_key(suffix: str) -> str:
    """Inclui o fornecedor para não misturar formatos no cache ao mudar FIPE_PROVIDER."""
    prov = get_settings().fipe_provider.value
    return f"fipe:{prov}:{suffix}"


async def cached_get_fipe_tabelas(
    session: AsyncSession | None,
    client: httpx.AsyncClient,
    *,
    no_cache: bool,
) -> list[dict[str, Any]]:
    if not _use_cache(session, no_cache):
        return await dispatch_get_fipe_tabelas(client)
    assert session is not None
    key = _cache_key("tabelas:v1")
    hit = await fipe_cache_repository.get_payload_if_valid(session, key)
    if hit is not None:
        return hit
    data = await dispatch_get_fipe_tabelas(client)
    await fipe_cache_repository.set_payload(
        session,
        cache_key=key,
        payload=data,
        ttl_seconds=_ttl(),
    )
    return data


async def cached_get_fipe_marcas(
    session: AsyncSession | None,
    client: httpx.AsyncClient,
    tipo_veiculo: FipeTipoVeiculo,
    tabela_referencia: int | None,
    *,
    no_cache: bool,
) -> list[dict[str, Any]]:
    if not _use_cache(session, no_cache):
        return await dispatch_get_fipe_marcas(client, tipo_veiculo, tabela_referencia)
    assert session is not None
    tkey = tabela_referencia if tabela_referencia is not None else "_latest"
    key = _cache_key(f"marcas:v1:{tipo_veiculo}:t={tkey}")
    hit = await fipe_cache_repository.get_payload_if_valid(session, key)
    if hit is not None:
        return hit
    data = await dispatch_get_fipe_marcas(client, tipo_veiculo, tabela_referencia)
    await fipe_cache_repository.set_payload(
        session,
        cache_key=key,
        payload=data,
        ttl_seconds=_ttl(),
    )
    return data


async def cached_get_fipe_veiculos_por_marca(
    session: AsyncSession | None,
    client: httpx.AsyncClient,
    tipo_veiculo: FipeTipoVeiculo,
    codigo_marca: int,
    tabela_referencia: int | None,
    *,
    no_cache: bool,
) -> list[dict[str, Any]]:
    if not _use_cache(session, no_cache):
        return await dispatch_get_fipe_veiculos_por_marca(
            client,
            tipo_veiculo,
            codigo_marca,
            tabela_referencia,
        )
    assert session is not None
    tkey = tabela_referencia if tabela_referencia is not None else "_latest"
    key = _cache_key(f"veiculos:v1:{tipo_veiculo}:m={codigo_marca}:t={tkey}")
    hit = await fipe_cache_repository.get_payload_if_valid(session, key)
    if hit is not None:
        return hit
    data = await dispatch_get_fipe_veiculos_por_marca(
        client, tipo_veiculo, codigo_marca, tabela_referencia
    )
    await fipe_cache_repository.set_payload(
        session,
        cache_key=key,
        payload=data,
        ttl_seconds=_ttl(),
    )
    return data


async def cached_get_fipe_preco(
    session: AsyncSession | None,
    client: httpx.AsyncClient,
    codigo_fipe: str,
    tabela_referencia: int | None,
    *,
    no_cache: bool,
) -> list[dict[str, Any]]:
    if not _use_cache(session, no_cache):
        return await dispatch_get_fipe_preco(client, codigo_fipe, tabela_referencia)
    assert session is not None
    tkey = tabela_referencia if tabela_referencia is not None else "_latest"
    key = _cache_key(f"preco:v1:{codigo_fipe}:t={tkey}")
    hit = await fipe_cache_repository.get_payload_if_valid(session, key)
    if hit is not None:
        return hit
    data = await dispatch_get_fipe_preco(client, codigo_fipe, tabela_referencia)
    await fipe_cache_repository.set_payload(
        session,
        cache_key=key,
        payload=data,
        ttl_seconds=_ttl(),
    )
    return data


async def cached_get_fipe_variantes_por_modelo(
    session: AsyncSession | None,
    client: httpx.AsyncClient,
    tipo_veiculo: FipeTipoVeiculo,
    marca_id: int,
    modelo_id: int,
    tabela_referencia: int | None,
    *,
    no_cache: bool,
) -> list[dict[str, Any]]:
    if get_settings().fipe_provider != FipeProvider.parallelum:
        raise ValueError("variantes_por_modelo: requer FIPE_PROVIDER=parallelum")
    if not _use_cache(session, no_cache):
        return await dispatch_get_fipe_variantes_por_modelo(
            client, tipo_veiculo, marca_id, modelo_id, tabela_referencia
        )
    assert session is not None
    tkey = tabela_referencia if tabela_referencia is not None else "_latest"
    key = _cache_key(f"variantes:v1:{tipo_veiculo}:m={marca_id}:md={modelo_id}:t={tkey}")
    hit = await fipe_cache_repository.get_payload_if_valid(session, key)
    if hit is not None:
        return hit
    data = await dispatch_get_fipe_variantes_por_modelo(
        client, tipo_veiculo, marca_id, modelo_id, tabela_referencia
    )
    await fipe_cache_repository.set_payload(
        session,
        cache_key=key,
        payload=data,
        ttl_seconds=_ttl(),
    )
    return data
