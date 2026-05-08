"""Parser XML Revendamais com proteções contra XXE e DoS."""

from __future__ import annotations

import logging
import re
from decimal import Decimal, InvalidOperation
from typing import Any

from defusedxml import ElementTree as DefusedET
from defusedxml.common import DefusedXmlException
from defusedxml.ElementTree import ParseError

logger = logging.getLogger(__name__)

MAX_XML_SIZE_BYTES = 10 * 1024 * 1024
MAX_VEHICLES_PER_IMPORT = 1000
MAX_STRING_FIELD_LENGTH = 500


class XMLSecurityError(ValueError):
    """Exceção levantada quando XML viola políticas de segurança."""


def _parse_money(raw: str | None) -> Decimal | None:
    if not raw:
        return None
    s = str(raw).strip()
    if not s:
        return None
    try:
        if "," in s:
            s = s.replace(".", "").replace(",", ".")
        return Decimal(s)
    except InvalidOperation:
        return None


def _sanitize_string(value: str | None, max_length: int = MAX_STRING_FIELD_LENGTH) -> str | None:
    """Remove caracteres de controle e limita o tamanho de campos textuais."""
    if value is None:
        return None

    sanitized = value.strip()
    sanitized = "".join(ch for ch in sanitized if ch.isprintable() or ch in "\n\r\t")
    if len(sanitized) > max_length:
        sanitized = sanitized[:max_length]
    return sanitized if sanitized else None


def _local(tag: str) -> str:
    if "}" in tag:
        return tag.rsplit("}", 1)[-1]
    return tag


def _find_text(parent: Any, *candidates: str) -> str | None:
    """Primeiro filho cujo nome local coincide (case-insensitive)."""
    want = {c.lower() for c in candidates}
    for ch in parent:
        if _local(ch.tag).lower() in want:
            return _sanitize_string(ch.text)
    return None


def _findall_records(root: Any) -> list[Any]:
    """Detecta nós de veículo para XML Revendamais nos formatos conhecidos."""
    root_tag = _local(root.tag).upper()
    if root_tag == "ADS":
        record_tag = "AD"
    elif root_tag == "VEICULOS":
        record_tag = "VEICULO"
    else:
        raise XMLSecurityError(
            f"Tag raiz inválida. Esperado 'ADS' ou 'Veiculos', recebido '{_local(root.tag)}'"
        )

    return [el for el in root if _local(el.tag).upper() == record_tag]


def _parse_year(raw: str | None) -> int | None:
    if not raw:
        return None
    match = re.search(r"(19|20)\d{2}", raw)
    return int(match.group(0)) if match else None


def _parse_int_digits(raw: str | None) -> int | None:
    if not raw:
        return None
    digits = re.sub(r"\D", "", raw)
    if not digits:
        return None
    try:
        return int(digits)
    except ValueError:
        return None


def _compose_model(model: str | None, version: str | None) -> str:
    parts = [part for part in (model, version) if part]
    return " ".join(parts)


def _parse_vehicle_element(el: Any) -> dict[str, Any] | None:
    codigo = _find_text(el, "ID", "CODIGO", "codigo")
    if not codigo:
        return None

    marca = _find_text(el, "MAKE", "MARCA", "marca") or ""
    modelo = _find_text(el, "MODEL", "MODELO", "modelo") or ""
    versao = _find_text(el, "VERSAO", "versao")
    model_str = _compose_model(modelo, versao)
    year = _parse_year(_find_text(el, "YEAR", "ANO_MODELO", "ano_modelo", "ano_fabricacao"))
    mileage = _parse_int_digits(_find_text(el, "MILEAGE", "KM", "km"))
    plate = _find_text(el, "PLATE", "PLACA", "placa")
    color = _find_text(el, "COLOR", "COR", "cor")
    fuel = _find_text(el, "FUEL", "COMBUSTIVEL", "combustivel")
    trans = _find_text(el, "GEAR", "CAMBIO", "cambio")
    planned = _parse_money(_find_text(el, "PRICE", "PRECO", "preco", "VALOR", "valor"))
    opcionais = _find_text(el, "opcionais", "Opcionais", "OPCIONAIS", "opcional")
    observacoes = _find_text(el, "observacoes", "Observacoes", "observações", "Observações")
    fipe_codigo = _find_text(el, "FIPE", "FIPE_CODIGO", "fipe_codigo")
    ref_fipe = _parse_money(_find_text(el, "VALOR_FIPE", "FIPE_VALOR", "fipe_valor"))

    return {
        "external_reference": codigo,
        "brand": marca,
        "model": model_str,
        "model_year": year,
        "mileage_km": mileage,
        "plate": plate,
        "color": color,
        "fuel_type": fuel,
        "transmission": trans,
        "planned_sale_price": planned,
        "opcionais": opcionais,
        "observacoes": observacoes,
        "fipe_codigo": fipe_codigo,
        "reference_fipe_price": ref_fipe,
    }


def parse_revendamais_xml_bytes(content: bytes) -> list[dict[str, Any]]:
    """Parseia XML RevendaMais com proteções contra XXE, XML bomb e DoS por volume."""
    if len(content) > MAX_XML_SIZE_BYTES:
        raise XMLSecurityError(
            "XML excede tamanho máximo permitido: "
            f"{len(content)} bytes > {MAX_XML_SIZE_BYTES} bytes"
        )

    try:
        root = DefusedET.fromstring(content)
    except ParseError:
        raise
    except DefusedXmlException as exc:
        raise XMLSecurityError(f"XML rejeitado por motivos de segurança: {exc}") from exc
    except Exception as exc:
        raise XMLSecurityError(f"XML rejeitado por motivos de segurança: {exc}") from exc

    records = _findall_records(root)
    if len(records) > MAX_VEHICLES_PER_IMPORT:
        raise XMLSecurityError(
            f"XML excede limite de veículos: {len(records)} > {MAX_VEHICLES_PER_IMPORT}"
        )

    logger.info("Revendamais XML: %s elemento(s) <AD> encontrado(s)", len(records))
    out: list[dict[str, Any]] = []
    for el in records:
        vehicle = _parse_vehicle_element(el)
        if vehicle is not None:
            out.append(vehicle)
    return out
