"""Cliente FIPE via Parallelum (fipe.online / fipe.parallelum.com.br API v2)."""

from __future__ import annotations

import re
from typing import Any, Literal

import httpx

from bee_autoprofit.application.brasilapi_fipe_service import BrasilApiFipeError, FipeTipoVeiculo
from bee_autoprofit.config import get_settings

VehicleTypeEn = Literal["cars", "motorcycles", "trucks"]

_FIPE_CODE_RE = re.compile(r"^\d{6}-\d$")


def _tipo_pt_to_en(tipo: FipeTipoVeiculo) -> VehicleTypeEn:
    return {"carros": "cars", "motos": "motorcycles", "caminhoes": "trucks"}[tipo]


def _headers() -> dict[str, str]:
    tok = get_settings().fipe_parallelum_subscription_token
    if tok and str(tok).strip():
        return {"X-Subscription-Token": str(tok).strip()}
    return {}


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
    return text[:400] if text else response.reason_phrase


def _raise_for_status(response: httpx.Response, *, ctx: str) -> None:
    if response.is_success:
        return
    detail = _detail_from_response(response)
    if response.status_code == 404:
        raise BrasilApiFipeError(404, f"{ctx}: {detail}" if detail else ctx)
    if response.status_code == 400:
        raise BrasilApiFipeError(400, detail)
    raise BrasilApiFipeError(
        502,
        f"FIPE Parallelum ({ctx}) — HTTP {response.status_code}: {detail}",
    )


def _ref_params(tabela_referencia: int | None) -> dict[str, Any]:
    if tabela_referencia is None:
        return {}
    return {"reference": tabela_referencia}


async def parallelum_get_references(client: httpx.AsyncClient) -> list[dict[str, Any]]:
    r = await client.get("references", headers=_headers())
    _raise_for_status(r, ctx="referências")
    data = r.json()
    if not isinstance(data, list):
        raise BrasilApiFipeError(502, "Resposta inválida (referências FIPE)")
    out: list[dict[str, Any]] = []
    for row in data:
        if not isinstance(row, dict):
            continue
        code = row.get("code") or row.get("Codigo")
        month = row.get("month") or row.get("Mes")
        if code is not None and month is not None:
            out.append({"codigo": int(str(code)), "mes": str(month).strip()})
    if not out:
        raise BrasilApiFipeError(502, "Lista de referências FIPE vazia")
    return out


async def parallelum_latest_reference_code(client: httpx.AsyncClient) -> int:
    rows = await parallelum_get_references(client)
    return int(rows[0]["codigo"])


async def parallelum_get_tabelas(client: httpx.AsyncClient) -> list[dict[str, Any]]:
    return await parallelum_get_references(client)


async def parallelum_get_marcas(
    client: httpx.AsyncClient,
    tipo_veiculo: FipeTipoVeiculo,
    tabela_referencia: int | None,
) -> list[dict[str, Any]]:
    vt = _tipo_pt_to_en(tipo_veiculo)
    ref = (
        tabela_referencia
        if tabela_referencia is not None
        else await parallelum_latest_reference_code(client)
    )
    r = await client.get(f"{vt}/brands", params={"reference": ref}, headers=_headers())
    _raise_for_status(r, ctx="marcas")
    data = r.json()
    if not isinstance(data, list):
        raise BrasilApiFipeError(502, "Resposta inválida (marcas)")
    out: list[dict[str, Any]] = []
    for row in data:
        if not isinstance(row, dict):
            continue
        code = row.get("code") or row.get("codigo")
        name = row.get("name") or row.get("nome")
        if code is not None and name is not None:
            out.append({"nome": str(name), "valor": str(code)})
    return out


async def parallelum_get_veiculos_por_marca(
    client: httpx.AsyncClient,
    tipo_veiculo: FipeTipoVeiculo,
    codigo_marca: int,
    tabela_referencia: int | None,
) -> list[dict[str, Any]]:
    """Linhas para a UI: nome + id interno Parallelum (consulta de variantes)."""
    vt = _tipo_pt_to_en(tipo_veiculo)
    ref = (
        tabela_referencia
        if tabela_referencia is not None
        else await parallelum_latest_reference_code(client)
    )
    r = await client.get(
        f"{vt}/brands/{codigo_marca}/models",
        params={"reference": ref},
        headers=_headers(),
    )
    _raise_for_status(r, ctx="modelos")
    data = r.json()
    if not isinstance(data, list):
        raise BrasilApiFipeError(502, "Resposta inválida (modelos)")
    out: list[dict[str, Any]] = []
    for row in data:
        if not isinstance(row, dict):
            continue
        code = row.get("code") or row.get("codigo")
        name = row.get("name") or row.get("nome")
        if code is None or name is None:
            continue
        mid = int(str(code))
        label = str(name).strip()
        out.append(
            {
                "nome": label,
                "modelo": label,
                "codigo": None,
                "parallelum_model_id": mid,
            }
        )
    return out


def _detail_row_to_brasilapi_shape(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "valor": str(row.get("price") or row.get("Valor") or ""),
        "marca": str(row.get("brand") or row.get("Marca") or ""),
        "modelo": str(row.get("model") or row.get("Modelo") or ""),
        "anoModelo": int(row.get("modelYear") or row.get("AnoModelo") or 0),
        "combustivel": row.get("fuel") or row.get("Combustivel"),
        "codigoFipe": str(row.get("codeFipe") or row.get("CodigoFipe") or ""),
        "mesReferencia": (row.get("referenceMonth") or row.get("MesReferencia") or ""),
        "tipoVeiculo": row.get("vehicleType") or row.get("TipoVeiculo"),
        "siglaCombustivel": row.get("fuelAcronym") or row.get("SiglaCombustivel"),
        "dataConsulta": None,
    }


async def parallelum_get_vehicle_detail(
    client: httpx.AsyncClient,
    vehicle_type: VehicleTypeEn,
    fipe_code: str,
    year_id: str,
    tabela_referencia: int | None,
) -> dict[str, Any]:
    params = _ref_params(tabela_referencia)
    path = f"{vehicle_type}/{fipe_code.strip()}/years/{year_id}"
    r = await client.get(path, params=params or None, headers=_headers())
    _raise_for_status(r, ctx="preço por ano")
    data = r.json()
    if not isinstance(data, dict):
        raise BrasilApiFipeError(502, "Resposta inválida (detalhe FIPE)")
    return data


async def _resolve_vehicle_type_for_fipe_code(
    client: httpx.AsyncClient,
    fipe_code: str,
    tabela_referencia: int | None,
) -> tuple[VehicleTypeEn, list[dict[str, Any]]]:
    params = _ref_params(tabela_referencia)
    code = fipe_code.strip()
    for vt in ("cars", "motorcycles", "trucks"):
        r = await client.get(f"{vt}/{code}/years", params=params or None, headers=_headers())
        if r.status_code != 200:
            continue
        data = r.json()
        if isinstance(data, list) and len(data) > 0:
            return vt, data  # type: ignore[return-value]
    raise BrasilApiFipeError(404, "Código FIPE não encontrado para carros, motos ou camiões.")


def _sort_year_codes(years: list[dict[str, Any]]) -> list[dict[str, Any]]:
    def key(row: dict[str, Any]) -> tuple[int, int]:
        c = str(row.get("code") or row.get("codigo") or "")
        parts = c.split("-", 1)
        try:
            y = int(parts[0])
        except ValueError:
            y = 0
        suf = 0
        if len(parts) > 1:
            try:
                suf = int(parts[1])
            except ValueError:
                suf = 0
        return (y, suf)

    return sorted(years, key=key, reverse=True)


async def parallelum_get_fipe_preco(
    client: httpx.AsyncClient,
    codigo_fipe: str,
    tabela_referencia: int | None,
) -> list[dict[str, Any]]:
    if not _FIPE_CODE_RE.match(codigo_fipe.strip()):
        raise BrasilApiFipeError(400, "Código FIPE inválido (esperado formato 000000-0).")
    max_n = max(1, get_settings().fipe_parallelum_max_variants_per_fipe_lookup)
    vt, years_raw = await _resolve_vehicle_type_for_fipe_code(
        client, codigo_fipe, tabela_referencia
    )
    years = _sort_year_codes([y for y in years_raw if isinstance(y, dict)])
    years = years[:max_n]
    out: list[dict[str, Any]] = []
    for yrow in years:
        yid = str(yrow.get("code") or yrow.get("codigo") or "").strip()
        if not yid:
            continue
        try:
            detail = await parallelum_get_vehicle_detail(
                client, vt, codigo_fipe, yid, tabela_referencia
            )
        except BrasilApiFipeError:
            continue
        out.append(_detail_row_to_brasilapi_shape(detail))
    if not out:
        raise BrasilApiFipeError(404, "Nenhum preço FIPE encontrado para este código (Parallelum).")
    return out


async def parallelum_get_variantes_por_modelo(
    client: httpx.AsyncClient,
    tipo_veiculo: FipeTipoVeiculo,
    marca_id: int,
    modelo_id: int,
    tabela_referencia: int | None,
) -> list[dict[str, Any]]:
    vt = _tipo_pt_to_en(tipo_veiculo)
    ref = (
        tabela_referencia
        if tabela_referencia is not None
        else await parallelum_latest_reference_code(client)
    )
    r = await client.get(
        f"{vt}/brands/{marca_id}/models/{modelo_id}/years",
        params={"reference": ref},
        headers=_headers(),
    )
    _raise_for_status(r, ctx="anos do modelo")
    data = r.json()
    if not isinstance(data, list) or not data:
        raise BrasilApiFipeError(404, "Sem anos/combustíveis para este modelo.")
    max_n = max(1, get_settings().fipe_parallelum_max_variants_per_fipe_lookup)
    years = _sort_year_codes([y for y in data if isinstance(y, dict)])[:max_n]
    out: list[dict[str, Any]] = []
    for yrow in years:
        yid = str(yrow.get("code") or yrow.get("codigo") or "").strip()
        if not yid:
            continue
        r2 = await client.get(
            f"{vt}/brands/{marca_id}/models/{modelo_id}/years/{yid}",
            params={"reference": ref},
            headers=_headers(),
        )
        if not r2.is_success:
            continue
        detail = r2.json()
        if not isinstance(detail, dict):
            continue
        out.append(_detail_row_to_brasilapi_shape(detail))
    if not out:
        raise BrasilApiFipeError(
            404,
            "Não foi possível obter preços para as variantes deste modelo.",
        )
    return out
