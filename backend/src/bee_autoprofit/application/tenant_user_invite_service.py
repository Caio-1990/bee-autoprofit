"""Convites para utilizadores numa loja existente (admin → equipa)."""

from __future__ import annotations

import hashlib
import logging
import secrets
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from bee_autoprofit.application import user_service
from bee_autoprofit.config import get_settings
from bee_autoprofit.domain.capabilities import VehicleScope
from bee_autoprofit.domain.user_role import UserRole
from bee_autoprofit.infrastructure.models.tenant import Tenant
from bee_autoprofit.infrastructure.models.tenant_user_invite import TenantUserInvite
from bee_autoprofit.infrastructure.models.user import User
from bee_autoprofit.infrastructure.security import create_access_token

logger = logging.getLogger(__name__)


def _normalize_email(email: str) -> str:
    return email.strip().lower()


def _mask_email(email: str) -> str:
    if "@" not in email:
        return "***"
    local, _, domain = email.partition("@")
    if len(local) <= 1:
        return f"*@{domain}"
    return f"{local[0]}***@{domain}"


@dataclass(frozen=True)
class TenantInviteCreated:
    raw_token: str
    expires_at: datetime
    email: str
    invite_url: str


@dataclass(frozen=True)
class TenantInvitePreview:
    email_masked: str
    tenant_name: str
    role: str
    expires_at: datetime


async def _pending_invite_for_email(
    session: AsyncSession, *, tenant_id: UUID, email_norm: str
) -> TenantUserInvite | None:
    r = await session.execute(
        select(TenantUserInvite).where(
            TenantUserInvite.tenant_id == tenant_id,
            TenantUserInvite.email == email_norm,
            TenantUserInvite.used_at.is_(None),
        )
    )
    return r.scalar_one_or_none()


async def create_tenant_user_invite(
    session: AsyncSession,
    *,
    actor: User,
    email: str,
    role: UserRole,
    vehicle_scope: str | None,
    permission_overrides: dict[str, bool] | None,
    expires_in_days: int,
    note: str | None,
) -> TenantInviteCreated:
    if actor.role != UserRole.admin.value and role == UserRole.admin:
        raise ValueError("Apenas administradores podem convidar outro administrador.")

    norm = _normalize_email(email)
    existing_user = await session.scalar(select(User).where(User.email == norm))
    if existing_user is not None:
        raise ValueError("Este e-mail já tem conta na plataforma.")

    pending = await _pending_invite_for_email(session, tenant_id=actor.tenant_id, email_norm=norm)
    if pending is not None:
        raise ValueError("Já existe um convite pendente para este e-mail nesta loja.")

    raw = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(raw.encode()).hexdigest()
    expires = datetime.now(UTC) + timedelta(days=expires_in_days)
    vs = (
        vehicle_scope
        if vehicle_scope is not None
        else (VehicleScope.assigned.value if role == UserRole.vendedor else VehicleScope.all.value)
    )

    note_clean: str | None = None
    if note is not None:
        s = note.strip()
        if s:
            note_clean = s[:500]

    row = TenantUserInvite(
        tenant_id=actor.tenant_id,
        email=norm,
        token_hash=token_hash,
        expires_at=expires,
        invited_by_user_id=actor.id,
        role=role.value,
        vehicle_scope=vs,
        permission_overrides=permission_overrides,
        note=note_clean,
    )
    session.add(row)
    await session.flush()

    settings = get_settings()
    base = settings.public_app_url.rstrip("/")
    invite_url = f"{base}/invite/employee?token={raw}"

    if settings.smtp_host:
        logger.warning(
            "Convite de equipa criado; SMTP ainda sem envio automático — enviar manualmente: %s → %s",
            norm,
            invite_url,
        )
    else:
        logger.info("Convite de equipa (sem SMTP): %s → %s", norm, invite_url)

    return TenantInviteCreated(raw_token=raw, expires_at=expires, email=norm, invite_url=invite_url)


async def preview_tenant_user_invite(
    session: AsyncSession, *, raw_token: str
) -> TenantInvitePreview:
    token_hash = hashlib.sha256(raw_token.encode()).hexdigest()
    row = await session.scalar(select(TenantUserInvite).where(TenantUserInvite.token_hash == token_hash))
    if row is None:
        raise ValueError("Convite inválido.")
    now = datetime.now(UTC)
    if row.used_at is not None:
        raise ValueError("Convite já utilizado.")
    if row.expires_at < now:
        raise ValueError("Convite expirado.")

    tenant = await session.get(Tenant, row.tenant_id)
    name = tenant.name if tenant else "Loja"
    return TenantInvitePreview(
        email_masked=_mask_email(row.email),
        tenant_name=name,
        role=row.role,
        expires_at=row.expires_at,
    )


async def accept_tenant_user_invite(
    session: AsyncSession, *, raw_token: str, password: str
) -> tuple[str, User]:
    token_hash = hashlib.sha256(raw_token.encode()).hexdigest()
    row = await session.scalar(select(TenantUserInvite).where(TenantUserInvite.token_hash == token_hash))
    if row is None:
        raise ValueError("Convite inválido.")
    now = datetime.now(UTC)
    if row.used_at is not None:
        raise ValueError("Convite já utilizado.")
    if row.expires_at < now:
        raise ValueError("Convite expirado.")

    norm = row.email
    existing = await session.scalar(select(User).where(User.email == norm))
    if existing is not None:
        raise ValueError("Este e-mail já está registado.")

    role = UserRole(row.role)
    user = await user_service.create_user(
        session,
        tenant_id=row.tenant_id,
        email=norm,
        password=password,
        role=role,
        vehicle_scope=row.vehicle_scope,
        permission_overrides=row.permission_overrides,
    )
    row.used_at = now
    await session.flush()

    token = create_access_token(
        subject_user_id=user.id,
        tenant_id=user.tenant_id,
        email=user.email,
        role=user.role,
    )
    return token, user
