"""Validação e normalização de CPF (11 dígitos, verificadores)."""

from __future__ import annotations


def normalize_cpf_digits(raw: str) -> str:
    """Aceita entrada com ou sem máscara; devolve 11 dígitos ou levanta ValueError."""
    s = "".join(c for c in str(raw) if c.isdigit())
    if len(s) != 11:
        raise ValueError("CPF deve ter 11 dígitos.")
    if s == s[0] * 11:
        raise ValueError("CPF inválido.")
    if not _check_digits(s):
        raise ValueError("CPF inválido (dígitos verificadores).")
    return s


def format_cpf_display(digits: str) -> str:
    if len(digits) != 11:
        return digits
    return f"{digits[:3]}.{digits[3:6]}.{digits[6:9]}-{digits[9:]}"


def _check_digits(cpf: str) -> bool:
    def dv(base: str, factor_start: int) -> int:
        s = 0
        for i, ch in enumerate(base):
            s += int(ch) * (factor_start - i)
        r = (s * 10) % 11
        return 0 if r == 10 else r

    d1 = dv(cpf[:9], 10)
    if d1 != int(cpf[9]):
        return False
    d2 = dv(cpf[:10], 11)
    return d2 == int(cpf[10])
