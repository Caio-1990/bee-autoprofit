"""Gestão de utilizadores no tenant (Épico C)."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from bee_autoprofit.domain.capabilities import VehicleScope
from bee_autoprofit.domain.user_role import UserRole
from bee_autoprofit.infrastructure.models.user import User
from bee_autoprofit.infrastructure.security import hash_password


def _normalize_email(email: str) -> str:
    return email.strip().lower()


def _default_vehicle_scope(role: UserRole) -> str:
    if role == UserRole.vendedor:
        return VehicleScope.assigned.value
    return VehicleScope.all.value


async def list_users(session: AsyncSession, *, tenant_id: UUID) -> list[User]:
    result = await session.execute(
        select(User).where(User.tenant_id == tenant_id).order_by(User.email)
    )
    return list(result.scalars().all())


async def get_user_in_tenant(
    session: AsyncSession, *, tenant_id: UUID, user_id: UUID
) -> User | None:
    u = await session.get(User, user_id)
    if u is None or u.tenant_id != tenant_id:
        return None
    return u


async def create_user(
    session: AsyncSession,
    *,
    tenant_id: UUID,
    email: str,
    password: str,
    role: UserRole,
    vehicle_scope: str | None,
    permission_overrides: dict[str, bool] | None,
) -> User:
    norm = _normalize_email(email)
    existing = await session.scalar(select(User).where(User.email == norm))
    if existing is not None:
        raise ValueError("Este e-mail já está registado.")

    vs = vehicle_scope if vehicle_scope is not None else _default_vehicle_scope(role)
    user = User(
        tenant_id=tenant_id,
        email=norm,
        password_hash=hash_password(password),
        role=role.value,
        vehicle_scope=vs,
        permission_overrides=permission_overrides,
        is_active=True,
        is_superadmin=False,
        force_2fa_setup=True,
    )
    session.add(user)
    await session.flush()
    return user


async def update_user_from_patch(session: AsyncSession, *, user: User, patch: dict) -> User:
    """Atualiza apenas chaves presentes em `patch` (model_dump exclude_unset)."""
    if "role" in patch and patch["role"] is not None:
        role = UserRole(patch["role"])
        user.role = role.value
        if "vehicle_scope" not in patch:
            user.vehicle_scope = _default_vehicle_scope(role)
    if "vehicle_scope" in patch and patch["vehicle_scope"] is not None:
        user.vehicle_scope = patch["vehicle_scope"]
    if "permission_overrides" in patch:
        user.permission_overrides = patch["permission_overrides"]
    if "is_active" in patch and patch["is_active"] is not None:
        user.is_active = patch["is_active"]
    await session.flush()
    return user
