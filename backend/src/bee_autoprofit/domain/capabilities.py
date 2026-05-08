"""Capacidades (RBAC) e resolução efetiva por perfil + overrides."""

from __future__ import annotations

from enum import StrEnum

from bee_autoprofit.domain.user_role import UserRole
from bee_autoprofit.infrastructure.models.user import User


class Capability(StrEnum):
    """Identificadores estáveis para checklist de permissões (API e futura UI)."""

    USERS_READ = "users.read"
    USERS_MANAGE = "users.manage"

    VEHICLES_READ = "vehicles.read"
    VEHICLES_WRITE = "vehicles.write"

    FINANCE_READ = "finance.read"
    FINANCE_WRITE = "finance.write"
    FINANCIAL_ENTRIES_EDIT = "financial.entries.edit"
    FINANCIAL_ENTRIES_DELETE = "financial.entries.delete"
    FINANCE_CASH_REGISTERS_MANAGE = "finance.cash_registers.manage"

    SETTINGS_READ = "settings.read"
    SETTINGS_WRITE = "settings.write"
    SIMULATOR_USE = "simulator.use"
    SUPERADMIN_MANAGE = "superadmin.manage"
    DASHBOARD_VIEW = "dashboard.view"

    EMPLOYEES_READ = "employees.read"
    EMPLOYEES_MANAGE = "employees.manage"

    COMMISSIONS_VIEW = "commissions.view"
    COMMISSIONS_MANAGE = "commissions.manage"
    REPORTS_VIEW = "reports.view"

    INTEGRATIONS_MANAGE = "integrations.manage"


class VehicleScope(StrEnum):
    """Âmbito de veículos (C2): todos na loja vs apenas atribuídos."""

    all = "all"
    assigned = "assigned"


# Defaults por perfil; overrides em User.permission_overrides aplicam-se por cima.
ROLE_DEFAULT_CAPABILITIES: dict[UserRole, frozenset[Capability]] = {
    UserRole.admin: frozenset(
        {
            Capability.USERS_READ,
            Capability.USERS_MANAGE,
            Capability.VEHICLES_READ,
            Capability.VEHICLES_WRITE,
            Capability.FINANCE_READ,
            Capability.FINANCE_WRITE,
            Capability.FINANCIAL_ENTRIES_EDIT,
            Capability.FINANCIAL_ENTRIES_DELETE,
            Capability.FINANCE_CASH_REGISTERS_MANAGE,
            Capability.SETTINGS_READ,
            Capability.SETTINGS_WRITE,
            Capability.SIMULATOR_USE,
            Capability.DASHBOARD_VIEW,
            Capability.EMPLOYEES_READ,
            Capability.EMPLOYEES_MANAGE,
            Capability.COMMISSIONS_VIEW,
            Capability.COMMISSIONS_MANAGE,
            Capability.REPORTS_VIEW,
            Capability.INTEGRATIONS_MANAGE,
        }
    ),
    UserRole.gerente: frozenset(
        {
            Capability.USERS_READ,
            Capability.VEHICLES_READ,
            Capability.VEHICLES_WRITE,
            Capability.FINANCE_READ,
            Capability.FINANCE_WRITE,
            Capability.FINANCIAL_ENTRIES_EDIT,
            Capability.FINANCIAL_ENTRIES_DELETE,
            Capability.FINANCE_CASH_REGISTERS_MANAGE,
            Capability.SETTINGS_READ,
            Capability.SIMULATOR_USE,
            Capability.DASHBOARD_VIEW,
            Capability.EMPLOYEES_READ,
            Capability.EMPLOYEES_MANAGE,
            Capability.COMMISSIONS_VIEW,
            Capability.COMMISSIONS_MANAGE,
            Capability.REPORTS_VIEW,
        }
    ),
    UserRole.vendedor: frozenset(
        {
            Capability.VEHICLES_READ,
            Capability.VEHICLES_WRITE,
            Capability.FINANCE_READ,
            Capability.SIMULATOR_USE,
            Capability.DASHBOARD_VIEW,
            Capability.EMPLOYEES_READ,
            Capability.COMMISSIONS_VIEW,
        }
    ),
    UserRole.assistente: frozenset(
        {
            Capability.VEHICLES_READ,
            Capability.FINANCE_READ,
            Capability.DASHBOARD_VIEW,
            Capability.EMPLOYEES_READ,
        }
    ),
}


def effective_capabilities(user: User) -> set[str]:
    """Conjunto final de capability strings (role + overrides)."""
    try:
        role = UserRole(user.role)
    except ValueError:
        role = UserRole.assistente
    base = set(ROLE_DEFAULT_CAPABILITIES.get(role, frozenset()))
    base_str = {c.value for c in base}

    overrides = user.permission_overrides or {}
    for key, allowed in overrides.items():
        k = str(key)
        if allowed is True:
            base_str.add(k)
        elif allowed is False:
            base_str.discard(k)
    if user.is_superadmin:
        base_str.add(Capability.SUPERADMIN_MANAGE.value)
    return base_str


def has_capability(user: User, capability: str) -> bool:
    return capability in effective_capabilities(user)
