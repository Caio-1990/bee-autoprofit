"""Tipos de funcionário e comissão (Épico R)."""

from __future__ import annotations

from enum import StrEnum


class EmployeeType(StrEnum):
    vendedor = "vendedor"
    mecanico = "mecanico"
    gerente = "gerente"
    assistente = "assistente"
    outro = "outro"


class CommissionType(StrEnum):
    percentage = "percentage"
    fixed_value = "fixed_value"
    hybrid = "hybrid"
