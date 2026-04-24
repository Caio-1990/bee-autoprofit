"""RBAC: capacidades efetivas e overrides (sem base de dados)."""

from types import SimpleNamespace

from bee_autoprofit.domain.capabilities import Capability, effective_capabilities
from bee_autoprofit.domain.user_role import UserRole


def _user(role: str, overrides: dict | None = None) -> SimpleNamespace:
    return SimpleNamespace(role=role, permission_overrides=overrides)


def test_admin_has_users_manage() -> None:
    caps = effective_capabilities(_user(UserRole.admin.value))
    assert Capability.USERS_MANAGE.value in caps
    assert Capability.VEHICLES_READ.value in caps


def test_vendedor_no_users_manage() -> None:
    caps = effective_capabilities(_user(UserRole.vendedor.value))
    assert Capability.USERS_MANAGE.value not in caps
    assert Capability.VEHICLES_READ.value in caps


def test_override_revokes() -> None:
    u = _user(UserRole.vendedor.value, {Capability.FINANCE_READ.value: False})
    caps = effective_capabilities(u)
    assert Capability.FINANCE_READ.value not in caps


def test_override_grants_extra() -> None:
    u = _user(UserRole.assistente.value, {Capability.USERS_READ.value: True})
    caps = effective_capabilities(u)
    assert Capability.USERS_READ.value in caps
