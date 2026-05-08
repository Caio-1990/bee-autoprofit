"""Parser e validação de URL Revendamais (Épico T)."""

import pytest

from bee_autoprofit.application import crm_import_service
from bee_autoprofit.domain.revendamais_xml import parse_revendamais_xml_bytes


def test_validate_revendamais_url_accepts_http_and_https() -> None:
    u = "http://app.revendamais.com.br/application/index.php/apiGeneratorXml/generator/x/t.xml"
    assert crm_import_service.validate_revendamais_url(u) == u
    u2 = "https://app.revendamais.com.br/path/file.xml"
    assert crm_import_service.validate_revendamais_url(u2) == u2


def test_validate_revendamais_url_rejects_wrong_host() -> None:
    with pytest.raises(ValueError, match="domínio"):
        crm_import_service.validate_revendamais_url("https://evil.com/x.xml")


def test_validate_revendamais_url_rejects_non_xml_suffix() -> None:
    with pytest.raises(ValueError, match="\\.xml"):
        crm_import_service.validate_revendamais_url("http://app.revendamais.com.br/x.json")


def test_parse_minimal_veiculos_wrapper() -> None:
    xml = b"""<?xml version="1.0" encoding="UTF-8"?>
<Veiculos>
  <Veiculo>
    <codigo>123456</codigo>
    <marca>TOYOTA</marca>
    <modelo>COROLLA</modelo>
    <versao>XEI 2.0</versao>
    <ano_fabricacao>2020</ano_fabricacao>
    <km>45000</km>
    <placa>ABC1D23</placa>
    <cor>PRATA</cor>
    <combustivel>FLEX</combustivel>
    <cambio>AUTOMATICO</cambio>
    <valor>89900,00</valor>
    <opcionais>Ar condicionado</opcionais>
    <observacoes>Nota A</observacoes>
    <fipe_codigo>004340-1</fipe_codigo>
    <fipe_valor>92500.00</fipe_valor>
  </Veiculo>
</Veiculos>
"""
    rows = parse_revendamais_xml_bytes(xml)
    assert len(rows) == 1
    r = rows[0]
    assert r["external_reference"] == "123456"
    assert r["brand"] == "TOYOTA"
    assert r["model"] == "COROLLA XEI 2.0"
    assert r["model_year"] == 2020
    assert r["mileage_km"] == 45000
    assert r["plate"] == "ABC1D23"
    assert r["color"] == "PRATA"
    assert r["fuel_type"] == "FLEX"
    assert r["transmission"] == "AUTOMATICO"
    assert r["planned_sale_price"] is not None and str(r["planned_sale_price"]) == "89900.00"
    assert r["reference_fipe_price"] is not None and str(r["reference_fipe_price"]) == "92500.00"
    assert "Nota A" in (r.get("observacoes") or "")
    assert r["fipe_codigo"] == "004340-1"
