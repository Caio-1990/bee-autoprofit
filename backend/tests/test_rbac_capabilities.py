"""RBAC: capacidades efetivas e overrides (sem base de dados)."""

from types import SimpleNamespace

from bee_autoprofit.domain.capabilities import Capability, effective_capabilities
from bee_autoprofit.domain.user_role import UserRole


def _user(role: str, overrides: dict | None = None) -> SimpleNamespace:
    return SimpleNamespace(role=role, permission_overrides=overrides, is_superadmin=False)


def test_admin_has_users_manage() -> None:
    caps = effective_capabilities(_user(UserRole.admin.value))
    assert Capability.USERS_MANAGE.value in caps
    assert Capability.VEHICLES_READ.value in caps
    assert Capability.EMPLOYEES_MANAGE.value in caps
    assert Capability.INTEGRATIONS_MANAGE.value in caps


def test_vendedor_no_users_manage() -> None:
    caps = effective_capabilities(_user(UserRole.vendedor.value))
    assert Capability.USERS_MANAGE.value not in caps
    assert Capability.VEHICLES_READ.value in caps
    assert Capability.COMMISSIONS_VIEW.value in caps
    assert Capability.COMMISSIONS_MANAGE.value not in caps
    assert Capability.REPORTS_VIEW.value not in caps


def test_gerente_has_commissions_and_reports() -> None:
    caps = effective_capabilities(_user(UserRole.gerente.value))
    assert Capability.COMMISSIONS_MANAGE.value in caps
    assert Capability.REPORTS_VIEW.value in caps
    assert Capability.INTEGRATIONS_MANAGE.value not in caps


def test_override_revokes() -> None:
    u = _user(UserRole.vendedor.value, {Capability.FINANCE_READ.value: False})
    caps = effective_capabilities(u)
    assert Capability.FINANCE_READ.value not in caps


def test_override_grants_extra() -> None:
    u = _user(UserRole.assistente.value, {Capability.USERS_READ.value: True})
    caps = effective_capabilities(u)
    assert Capability.USERS_READ.value in caps


def test_assistente_tem_dashboard_view() -> None:
    caps = effective_capabilities(_user(UserRole.assistente.value))
    assert Capability.DASHBOARD_VIEW.value in caps


def test_financial_entries_edit_only_admin_manager() -> None:
    admin_caps = effective_capabilities(_user(UserRole.admin.value))
    manager_caps = effective_capabilities(_user(UserRole.gerente.value))
    seller_caps = effective_capabilities(_user(UserRole.vendedor.value))
    assert Capability.FINANCIAL_ENTRIES_EDIT.value in admin_caps
    assert Capability.FINANCIAL_ENTRIES_EDIT.value in manager_caps
    assert Capability.FINANCIAL_ENTRIES_EDIT.value not in seller_caps
    assert Capability.FINANCIAL_ENTRIES_DELETE.value in admin_caps
    assert Capability.FINANCIAL_ENTRIES_DELETE.value in manager_caps
    assert Capability.FINANCIAL_ENTRIES_DELETE.value not in seller_caps
    assert Capability.DASHBOARD_VIEW.value in admin_caps
    assert Capability.DASHBOARD_VIEW.value in manager_caps
    assert Capability.DASHBOARD_VIEW.value in seller_caps
    assert Capability.EMPLOYEES_READ.value in seller_caps
    assert Capability.EMPLOYEES_MANAGE.value not in seller_caps
