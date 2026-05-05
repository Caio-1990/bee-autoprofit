"""Validação de CNPJ (normalização + dígitos verificadores)."""

from __future__ import annotations


def normalize_cnpj(raw: str) -> str:
    return "".join(ch for ch in raw if ch.isdigit())


def is_valid_cnpj(cnpj_digits: str) -> bool:
    if len(cnpj_digits) != 14 or not cnpj_digits.isdigit():
        return False
    if cnpj_digits == cnpj_digits[0] * 14:
        return False

    base = [int(ch) for ch in cnpj_digits[:12]]
    weights_1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    total_1 = sum(n * w for n, w in zip(base, weights_1, strict=True))
    dv1 = 11 - (total_1 % 11)
    if dv1 >= 10:
        dv1 = 0

    weights_2 = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    total_2 = sum(n * w for n, w in zip(base + [dv1], weights_2, strict=True))
    dv2 = 11 - (total_2 % 11)
    if dv2 >= 10:
        dv2 = 0

    return cnpj_digits[-2:] == f"{dv1}{dv2}"


def normalize_and_validate_cnpj(raw: str) -> str:
    digits = normalize_cnpj(raw)
    if not is_valid_cnpj(digits):
        raise ValueError("CNPJ inválido.")
    return digits
