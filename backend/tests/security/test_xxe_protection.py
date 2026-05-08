"""Testes de segurança para proteção contra XXE e DoS no parser RevendaMais."""

from __future__ import annotations

import pytest
from defusedxml.ElementTree import ParseError

from bee_autoprofit.domain.revendamais_xml import (
    MAX_STRING_FIELD_LENGTH,
    MAX_VEHICLES_PER_IMPORT,
    MAX_XML_SIZE_BYTES,
    XMLSecurityError,
    parse_revendamais_xml_bytes,
)


def _vehicle_xml(index: int = 1, *, brand: str = "volkswagen") -> bytes:
    return (
        f"<AD><ID>{index}</ID><MAKE>{brand}</MAKE><MODEL>gol</MODEL>"
        "<YEAR>2020</YEAR></AD>"
    ).encode()


class TestXXEProtection:
    def test_xxe_file_read_blocked(self) -> None:
        xxe_payload = b"""<?xml version="1.0"?>
        <!DOCTYPE foo [
            <!ENTITY xxe SYSTEM "file:///etc/passwd">
        ]>
        <ADS><AD><ID>1</ID><MAKE>&xxe;</MAKE></AD></ADS>
        """

        with pytest.raises((XMLSecurityError, ParseError)):
            parse_revendamais_xml_bytes(xxe_payload)

    def test_xxe_ssrf_blocked(self) -> None:
        xxe_payload = b"""<?xml version="1.0"?>
        <!DOCTYPE foo [
            <!ENTITY xxe SYSTEM "http://internal-network/secrets">
        ]>
        <ADS><AD><ID>1</ID><MAKE>&xxe;</MAKE></AD></ADS>
        """

        with pytest.raises((XMLSecurityError, ParseError)):
            parse_revendamais_xml_bytes(xxe_payload)

    def test_inline_entity_blocked(self) -> None:
        payload = b"""<?xml version="1.0"?>
        <!DOCTYPE foo [<!ENTITY brand "vw">]>
        <ADS><AD><ID>1</ID><MAKE>&brand;</MAKE></AD></ADS>
        """

        with pytest.raises((XMLSecurityError, ParseError)):
            parse_revendamais_xml_bytes(payload)


class TestBillionLaughsProtection:
    def test_billion_laughs_blocked(self) -> None:
        billion_laughs = b"""<?xml version="1.0"?>
        <!DOCTYPE lolz [
            <!ENTITY lol "lol">
            <!ENTITY lol2 "&lol;&lol;&lol;&lol;&lol;&lol;&lol;&lol;&lol;&lol;">
            <!ENTITY lol3 "&lol2;&lol2;&lol2;&lol2;&lol2;&lol2;&lol2;&lol2;&lol2;&lol2;">
            <!ENTITY lol4 "&lol3;&lol3;&lol3;&lol3;&lol3;&lol3;&lol3;&lol3;&lol3;&lol3;">
        ]>
        <ADS><AD><ID>1</ID><MAKE>&lol4;</MAKE></AD></ADS>
        """

        with pytest.raises((XMLSecurityError, ParseError)):
            parse_revendamais_xml_bytes(billion_laughs)


class TestXMLBombProtection:
    def test_xml_size_limit_enforced(self) -> None:
        huge_xml = b"<ADS>" + (b"<AD><MAKE>" + b"X" * 10000 + b"</MAKE></AD>") * 1100 + b"</ADS>"

        assert len(huge_xml) > MAX_XML_SIZE_BYTES
        with pytest.raises(XMLSecurityError, match="excede tamanho máximo"):
            parse_revendamais_xml_bytes(huge_xml)

    def test_xml_within_size_limit_accepted(self) -> None:
        valid_xml = b"""<ADS>
            <AD>
                <ID>1</ID>
                <MAKE>volkswagen</MAKE>
                <MODEL>gol 1.0</MODEL>
                <YEAR>2020</YEAR>
            </AD>
        </ADS>"""

        result = parse_revendamais_xml_bytes(valid_xml)
        assert len(result) == 1
        assert result[0]["brand"] == "volkswagen"


class TestVehicleLimitProtection:
    def test_vehicle_limit_enforced(self) -> None:
        vehicles_xml = b"".join(
            _vehicle_xml(i) for i in range(1, MAX_VEHICLES_PER_IMPORT + 2)
        )
        xml = b"<ADS>" + vehicles_xml + b"</ADS>"

        with pytest.raises(XMLSecurityError, match="excede limite de veículos"):
            parse_revendamais_xml_bytes(xml)

    def test_vehicle_at_limit_accepted(self) -> None:
        vehicles_xml = b"".join(_vehicle_xml(i) for i in range(1, MAX_VEHICLES_PER_IMPORT + 1))
        xml = b"<ADS>" + vehicles_xml + b"</ADS>"

        result = parse_revendamais_xml_bytes(xml)
        assert len(result) == MAX_VEHICLES_PER_IMPORT


class TestFieldSanitization:
    def test_control_characters_removed(self) -> None:
        xml = b"<ADS><AD><ID>1</ID><MAKE>vw\x7ftest</MAKE><MODEL>gol</MODEL></AD></ADS>"

        result = parse_revendamais_xml_bytes(xml)
        assert result[0]["brand"] == "vwtest"

    def test_extra_spaces_are_stripped(self) -> None:
        xml = b"<ADS><AD><ID>1</ID><MAKE>  volkswagen  </MAKE></AD></ADS>"

        result = parse_revendamais_xml_bytes(xml)
        assert result[0]["brand"] == "volkswagen"

    def test_excessive_length_truncated(self) -> None:
        long_brand = "X" * (MAX_STRING_FIELD_LENGTH + 100)
        xml = f"<ADS><AD><ID>1</ID><MAKE>{long_brand}</MAKE></AD></ADS>".encode()

        result = parse_revendamais_xml_bytes(xml)
        assert len(result[0]["brand"]) == MAX_STRING_FIELD_LENGTH

    def test_empty_text_field_becomes_none(self) -> None:
        xml = b"<ADS><AD><ID>1</ID><MAKE>vw</MAKE><PLATE>   </PLATE></AD></ADS>"

        result = parse_revendamais_xml_bytes(xml)
        assert result[0]["plate"] is None


class TestStructureValidation:
    def test_invalid_root_tag_rejected(self) -> None:
        xml = b"<INVALID><AD><ID>1</ID><MAKE>vw</MAKE></AD></INVALID>"

        with pytest.raises(XMLSecurityError, match="Tag raiz inválida"):
            parse_revendamais_xml_bytes(xml)

    def test_malformed_xml_raises_parse_error(self) -> None:
        xml = b"<ADS><AD><ID>1</ID></ADS>"

        with pytest.raises(ParseError):
            parse_revendamais_xml_bytes(xml)


class TestRegression:
    def test_valid_ads_xml_still_works(self) -> None:
        valid_xml = b"""<ADS>
            <AD>
                <ID>123456</ID>
                <MAKE>volkswagen</MAKE>
                <MODEL>gol 1.0 tec</MODEL>
                <YEAR>2020</YEAR>
                <PLATE>ABC1234</PLATE>
                <PRICE>35000.00</PRICE>
                <MILEAGE>50000</MILEAGE>
                <COLOR>branco</COLOR>
                <FUEL>flex</FUEL>
                <GEAR>manual</GEAR>
            </AD>
            <AD>
                <ID>123457</ID>
                <MAKE>fiat</MAKE>
                <MODEL>uno 1.0</MODEL>
                <YEAR>2019</YEAR>
            </AD>
        </ADS>"""

        result = parse_revendamais_xml_bytes(valid_xml)

        assert len(result) == 2
        assert result[0]["external_reference"] == "123456"
        assert result[0]["brand"] == "volkswagen"
        assert result[0]["model"] == "gol 1.0 tec"
        assert result[1]["brand"] == "fiat"

    def test_valid_veiculos_xml_still_works(self) -> None:
        valid_xml = b"""<Veiculos>
            <Veiculo>
                <codigo>123456</codigo>
                <marca>TOYOTA</marca>
                <modelo>COROLLA</modelo>
                <versao>XEI 2.0</versao>
                <ano_fabricacao>2020</ano_fabricacao>
                <km>45000</km>
            </Veiculo>
        </Veiculos>"""

        result = parse_revendamais_xml_bytes(valid_xml)

        assert len(result) == 1
        assert result[0]["brand"] == "TOYOTA"
        assert result[0]["model"] == "COROLLA XEI 2.0"
        assert result[0]["model_year"] == 2020
        assert result[0]["mileage_km"] == 45000
