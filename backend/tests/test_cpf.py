"""Validação de CPF (Épico R)."""

import pytest

from bee_autoprofit.domain.cpf import format_cpf_display, normalize_cpf_digits


def test_normalize_cpf_com_mascara() -> None:
    assert normalize_cpf_digits("529.982.247-25") == "52998224725"


def test_normalize_cpf_invalido() -> None:
    with pytest.raises(ValueError, match="verificadores"):
        normalize_cpf_digits("529.982.247-26")


def test_format_cpf_display() -> None:
    assert format_cpf_display("52998224725") == "529.982.247-25"
