from typing import Annotated, Literal

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from bee_autoprofit.api.deps import get_brasilapi_client, get_db, require_capability
from bee_autoprofit.api.schemas.fipe import (
    FipeMarcaOut,
    FipeModeloOut,
    FipePrecoLinhaOut,
    FipeTabelaReferenciaOut,
    fipe_rows_to_preco_out,
)
from bee_autoprofit.application.brasilapi_fipe_service import BrasilApiFipeError
from bee_autoprofit.application.fipe_brasilapi_cached import (
    cached_get_fipe_marcas,
    cached_get_fipe_preco,
    cached_get_fipe_tabelas,
    cached_get_fipe_variantes_por_modelo,
    cached_get_fipe_veiculos_por_marca,
)
from bee_autoprofit.config import FipeProvider, get_settings
from bee_autoprofit.domain.capabilities import Capability
from bee_autoprofit.infrastructure.models.user import User

router = APIRouter(prefix="/fipe", tags=["fipe"])


@router.get("/tabelas", response_model=list[FipeTabelaReferenciaOut])
async def listar_tabelas_fipe(
    client: Annotated[httpx.AsyncClient, Depends(get_brasilapi_client)],
    session: Annotated[AsyncSession, Depends(get_db)],
    _current: Annotated[User, Depends(require_capability(Capability.VEHICLES_READ.value))],
    no_cache: Annotated[bool, Query(description="Ignorar cache e ir direto à BrasilAPI")] = False,
) -> list[FipeTabelaReferenciaOut]:
    """Lista tabelas de referência FIPE (BrasilAPI), com cache opcional (J1)."""
    try:
        rows = await cached_get_fipe_tabelas(session, client, no_cache=no_cache)
    except BrasilApiFipeError as e:
        raise HTTPException(status_code=e.status_code, detail=e.message) from e
    return [FipeTabelaReferenciaOut.model_validate(r) for r in rows]


@router.get("/marcas/{tipo_veiculo}", response_model=list[FipeMarcaOut])
async def listar_marcas_fipe(
    tipo_veiculo: Literal["carros", "motos", "caminhoes"],
    client: Annotated[httpx.AsyncClient, Depends(get_brasilapi_client)],
    session: Annotated[AsyncSession, Depends(get_db)],
    _current: Annotated[User, Depends(require_capability(Capability.VEHICLES_READ.value))],
    tabela_referencia: Annotated[
        int | None,
        Query(description="Código da tabela FIPE; omitir = mais recente"),
    ] = None,
    no_cache: Annotated[bool, Query(description="Ignorar cache")] = False,
) -> list[FipeMarcaOut]:
    try:
        rows = await cached_get_fipe_marcas(
            session, client, tipo_veiculo, tabela_referencia, no_cache=no_cache
        )
    except BrasilApiFipeError as e:
        raise HTTPException(status_code=e.status_code, detail=e.message) from e
    return [FipeMarcaOut.model_validate(r) for r in rows]


@router.get(
    "/variantes/{tipo_veiculo}/{marca_id}/{modelo_id}",
    response_model=list[FipePrecoLinhaOut],
)
async def listar_variantes_por_modelo_parallelum(
    tipo_veiculo: Literal["carros", "motos", "caminhoes"],
    marca_id: int,
    modelo_id: int,
    client: Annotated[httpx.AsyncClient, Depends(get_brasilapi_client)],
    session: Annotated[AsyncSession, Depends(get_db)],
    _current: Annotated[User, Depends(require_capability(Capability.VEHICLES_READ.value))],
    tabela_referencia: Annotated[
        int | None,
        Query(description="Código da tabela FIPE (Parallelum reference); omitir = mais recente"),
    ] = None,
    no_cache: Annotated[bool, Query(description="Ignorar cache")] = False,
) -> list[FipePrecoLinhaOut]:
    """Preços por ano/combustível para um modelo (Parallelum / fipe.online API v2)."""
    if get_settings().fipe_provider != FipeProvider.parallelum:
        raise HTTPException(
            status_code=501,
            detail="Variantes por modelo só estão disponíveis com FIPE_PROVIDER=parallelum.",
        )
    try:
        rows = await cached_get_fipe_variantes_por_modelo(
            session,
            client,
            tipo_veiculo,
            marca_id,
            modelo_id,
            tabela_referencia,
            no_cache=no_cache,
        )
    except BrasilApiFipeError as e:
        raise HTTPException(status_code=e.status_code, detail=e.message) from e
    return fipe_rows_to_preco_out(rows)


@router.get("/veiculos/{tipo_veiculo}/{codigo_marca}", response_model=list[FipeModeloOut])
async def listar_modelos_por_marca(
    tipo_veiculo: Literal["carros", "motos", "caminhoes"],
    codigo_marca: int,
    client: Annotated[httpx.AsyncClient, Depends(get_brasilapi_client)],
    session: Annotated[AsyncSession, Depends(get_db)],
    _current: Annotated[User, Depends(require_capability(Capability.VEHICLES_READ.value))],
    tabela_referencia: Annotated[
        int | None,
        Query(description="Código da tabela FIPE; omitir = mais recente"),
    ] = None,
    no_cache: Annotated[bool, Query(description="Ignorar cache")] = False,
) -> list[FipeModeloOut]:
    try:
        rows = await cached_get_fipe_veiculos_por_marca(
            session,
            client,
            tipo_veiculo,
            codigo_marca,
            tabela_referencia,
            no_cache=no_cache,
        )
    except BrasilApiFipeError as e:
        raise HTTPException(status_code=e.status_code, detail=e.message) from e
    return [FipeModeloOut.model_validate(r) for r in rows]


@router.get("/preco/{codigo_fipe}", response_model=list[FipePrecoLinhaOut])
async def consultar_preco_fipe(
    codigo_fipe: str,
    client: Annotated[httpx.AsyncClient, Depends(get_brasilapi_client)],
    session: Annotated[AsyncSession, Depends(get_db)],
    _current: Annotated[User, Depends(require_capability(Capability.VEHICLES_READ.value))],
    tabela_referencia: Annotated[
        int | None,
        Query(description="Código da tabela; omitir = mais recente na BrasilAPI"),
    ] = None,
    no_cache: Annotated[bool, Query(description="Ignorar cache")] = False,
) -> list[FipePrecoLinhaOut]:
    try:
        rows = await cached_get_fipe_preco(
            session, client, codigo_fipe, tabela_referencia, no_cache=no_cache
        )
    except BrasilApiFipeError as e:
        raise HTTPException(status_code=e.status_code, detail=e.message) from e
    return fipe_rows_to_preco_out(rows)
