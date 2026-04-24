"""Perfis iniciais (Épico C expandirá permissões)."""

from enum import Enum


class UserRole(str, Enum):
    admin = "admin"
    vendedor = "vendedor"
    gerente = "gerente"
    assistente = "assistente"
