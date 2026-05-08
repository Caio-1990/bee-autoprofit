"""Casos de uso de autenticação."""

from __future__ import annotations

import hashlib
import logging
import secrets
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import UUID

import jwt
import pyotp
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from bee_autoprofit.config import get_settings
from bee_autoprofit.domain.capabilities import VehicleScope
from bee_autoprofit.domain.cnpj import normalize_and_validate_cnpj
from bee_autoprofit.domain.user_role import UserRole
from bee_autoprofit.infrastructure.models.password_reset import PasswordResetToken
from bee_autoprofit.infrastructure.models.registration_invite import RegistrationInvite
from bee_autoprofit.infrastructure.models.tenant import Tenant
from bee_autoprofit.infrastructure.models.user import User
from bee_autoprofit.infrastructure.resend_mail import (
    send_password_reset_email as send_reset_via_resend,
)
from bee_autoprofit.infrastructure.security import (
    TOKEN_USE_2FA_PENDING,
    create_access_token,
    create_two_fa_pending_token,
    decode_access_token,
    hash_password,
    verify_password,
)
from bee_autoprofit.infrastructure.smtp_mail import (
    send_password_reset_email as send_reset_via_smtp,
)

logger = logging.getLogger(__name__)


def _normalize_email(email: str) -> str:
    return email.strip().lower()


def _normalize_otp_input(code: str) -> str:
    return "".join(code.split())


def _backup_codes_plain() -> list[str]:
    return [secrets.token_hex(5).upper() for _ in range(10)]


def _totp_valid(secret: str, code_digits: str) -> bool:
    if len(code_digits) != 6 or not code_digits.isdigit():
        return False
    totp = pyotp.TOTP(secret)
    return bool(totp.verify(code_digits, valid_window=1))


async def _consume_backup_code_if_any(
    session: AsyncSession,
    user: User,
    *,
    normalized_code: str,
) -> bool:
    """Compara com hashes Argon2; em caso de correspondência remove uma entrada."""
    hashes = user.totp_backup_codes_hashes
    if not isinstance(hashes, list) or not hashes:
        return False
    for i, h in enumerate(list(hashes)):
        if not isinstance(h, str):
            continue
        if verify_password(normalized_code, h):
            remaining = [x for j, x in enumerate(hashes) if j != i and isinstance(x, str)]
            user.totp_backup_codes_hashes = remaining if remaining else None
            await session.flush()
            return True
    return False


@dataclass(frozen=True)
class LoginOutcome:
    access_token: str
    user: User
    requires_2fa: bool


async def _get_valid_registration_invite(
    session: AsyncSession,
    *,
    raw_token: str,
    email_norm: str,
    cnpj_norm: str,
) -> RegistrationInvite:
    token_hash = hashlib.sha256(raw_token.encode()).hexdigest()
    row = await session.scalar(
        select(RegistrationInvite).where(RegistrationInvite.token_hash == token_hash)
    )
    if row is None:
        raise ValueError("Convite inválido.")
    now = datetime.now(UTC)
    if row.used_at is not None:
        raise ValueError("Convite já utilizado.")
    if row.expires_at < now:
        raise ValueError("Convite expirado.")
    if row.email != email_norm:
        raise ValueError("Este convite foi emitido para outro e-mail.")
    if row.tenant_cnpj != cnpj_norm:
        raise ValueError("Este convite foi emitido para outro CNPJ.")
    return row


async def create_registration_invite(
    session: AsyncSession,
    *,
    tenant_name: str,
    tenant_cnpj: str,
    email: str,
    enable_crm_integration: bool = False,
    expires_in_days: int = 14,
    note: str | None = None,
) -> tuple[str, datetime]:
    """Gera token em claro uma vez; persistir só o hash."""
    norm = _normalize_email(email)
    cnpj_norm = normalize_and_validate_cnpj(tenant_cnpj)
    tenant_name_clean = tenant_name.strip()
    if not tenant_name_clean:
        raise ValueError("Nome da loja é obrigatório.")

    existing_tenant = await session.scalar(select(Tenant).where(Tenant.cnpj == cnpj_norm))
    if existing_tenant is not None:
        raise ValueError("Já existe uma loja com este CNPJ.")

    existing_user = await session.scalar(select(User).where(User.email == norm))
    if existing_user is not None:
        raise ValueError("Este e-mail já está registado.")

    raw = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(raw.encode()).hexdigest()
    expires = datetime.now(UTC) + timedelta(days=expires_in_days)
    note_clean: str | None = None
    if note is not None:
        stripped = note.strip()
        if stripped:
            note_clean = stripped[:500]
    row = RegistrationInvite(
        tenant_name=tenant_name_clean,
        tenant_cnpj=cnpj_norm,
        email=norm,
        token_hash=token_hash,
        expires_at=expires,
        note=note_clean,
        crm_integration_enabled=enable_crm_integration,
    )
    session.add(row)
    await session.flush()
    return raw, expires


async def register_tenant_and_admin(
    session: AsyncSession,
    *,
    tenant_name: str,
    cnpj: str,
    email: str,
    password: str,
    invite_token: str | None = None,
    enable_crm_integration: bool = False,
) -> tuple[str, User]:
    settings = get_settings()
    norm = _normalize_email(email)
    cnpj_norm = normalize_and_validate_cnpj(cnpj)
    tenant_name_clean = tenant_name.strip()
    if not tenant_name_clean:
        raise ValueError("Nome da loja é obrigatório.")
    invite_row: RegistrationInvite | None = None

    if settings.registration_requires_invite:
        if not invite_token or not invite_token.strip():
            raise ValueError(
                "É necessário um convite para criar uma loja. Contacte a equipa comercial."
            )
        invite_row = await _get_valid_registration_invite(
            session,
            raw_token=invite_token.strip(),
            email_norm=norm,
            cnpj_norm=cnpj_norm,
        )
        if invite_row.tenant_name.strip().casefold() != tenant_name_clean.casefold():
            raise ValueError("Este convite foi emitido para outro nome de loja.")
        tenant_name_clean = invite_row.tenant_name.strip()
        enable_crm_integration = bool(invite_row.crm_integration_enabled)

    existing = await session.scalar(select(User).where(User.email == norm))
    if existing is not None:
        raise ValueError("Este e-mail já está registado.")

    existing_tenant = await session.scalar(select(Tenant).where(Tenant.cnpj == cnpj_norm))
    if existing_tenant is not None:
        raise ValueError("Este CNPJ já está registado.")

    tenant = Tenant(
        name=tenant_name_clean,
        cnpj=cnpj_norm,
        crm_integration_enabled=enable_crm_integration,
    )
    session.add(tenant)
    await session.flush()

    user = User(
        tenant_id=tenant.id,
        email=norm,
        password_hash=hash_password(password),
        role=UserRole.admin.value,
        vehicle_scope=VehicleScope.all.value,
        permission_overrides=None,
        is_active=True,
        is_superadmin=False,
        force_2fa_setup=True,
    )
    session.add(user)
    await session.flush()

    if invite_row is not None:
        invite_row.used_at = datetime.now(UTC)

    token = create_access_token(
        subject_user_id=user.id,
        tenant_id=user.tenant_id,
        email=user.email,
        role=user.role,
    )
    return token, user


async def login(session: AsyncSession, *, email: str, password: str) -> LoginOutcome:
    norm = _normalize_email(email)
    user = await session.scalar(select(User).where(User.email == norm))
    if user is None or not user.is_active:
        raise ValueError("E-mail ou palavra-passe incorretos.")
    if not verify_password(password, user.password_hash):
        raise ValueError("E-mail ou palavra-passe incorretos.")

    if user.totp_enabled and user.totp_secret:
        pending = create_two_fa_pending_token(subject_user_id=user.id)
        return LoginOutcome(access_token=pending, user=user, requires_2fa=True)

    token = create_access_token(
        subject_user_id=user.id,
        tenant_id=user.tenant_id,
        email=user.email,
        role=user.role,
    )
    return LoginOutcome(access_token=token, user=user, requires_2fa=False)


async def complete_totp_login(
    session: AsyncSession,
    *,
    pending_token: str,
    code: str,
) -> tuple[str, User]:
    try:
        payload = decode_access_token(pending_token)
    except jwt.PyJWTError as e:
        raise ValueError("Token inválido ou expirado.") from e
    if payload.get("token_use") != TOKEN_USE_2FA_PENDING:
        raise ValueError("Token inválido.")
    try:
        uid = UUID(str(payload["sub"]))
    except (KeyError, ValueError) as e:
        raise ValueError("Token inválido.") from e

    user = await session.get(User, uid)
    if user is None or not user.is_active:
        raise ValueError("Utilizador inválido.")
    if not user.totp_enabled or not user.totp_secret:
        raise ValueError("2FA não está activo para esta conta.")

    compact = _normalize_otp_input(code)
    ok_totp = _totp_valid(user.totp_secret, compact)
    if not ok_totp:
        ok_backup = await _consume_backup_code_if_any(
            session, user, normalized_code=compact.upper()
        )
        if not ok_backup:
            raise ValueError("Código incorrecto.")

    token = create_access_token(
        subject_user_id=user.id,
        tenant_id=user.tenant_id,
        email=user.email,
        role=user.role,
    )
    return token, user


async def totp_setup_start(session: AsyncSession, user: User) -> tuple[str, str]:
    """Gera segredo TOTP pendente de confirmação (2FA ainda desactivado até confirm)."""
    if user.totp_enabled:
        raise ValueError("A verificação em dois passos já está activa.")
    secret = pyotp.random_base32()
    user.totp_secret = secret
    user.totp_backup_codes_hashes = None
    await session.flush()
    totp = pyotp.TOTP(secret)
    uri = totp.provisioning_uri(name=user.email, issuer_name="Bee AutoProfit")
    return secret, uri


async def totp_setup_confirm(session: AsyncSession, user: User, *, code: str) -> list[str]:
    if user.totp_enabled:
        raise ValueError("A verificação em dois passos já está activa.")
    if not user.totp_secret:
        raise ValueError("Inicie a configuração antes de confirmar o código.")
    compact = _normalize_otp_input(code)
    if not _totp_valid(user.totp_secret, compact):
        raise ValueError("Código incorrecto.")

    plain_codes = _backup_codes_plain()
    user.totp_backup_codes_hashes = [hash_password(c) for c in plain_codes]
    user.totp_enabled = True
    user.force_2fa_setup = False
    await session.flush()
    return plain_codes


async def totp_disable(
    session: AsyncSession,
    user: User,
    *,
    password: str,
    code: str,
) -> None:
    if not user.totp_enabled or not user.totp_secret:
        raise ValueError("A verificação em dois passos não está activa.")
    if not verify_password(password, user.password_hash):
        raise ValueError("Palavra-passe incorrecta.")

    compact = _normalize_otp_input(code)
    ok_totp = _totp_valid(user.totp_secret, compact)
    if not ok_totp:
        ok_backup = await _consume_backup_code_if_any(
            session, user, normalized_code=compact.upper()
        )
        if not ok_backup:
            raise ValueError("Código incorrecto.")

    user.totp_enabled = False
    user.totp_secret = None
    user.totp_backup_codes_hashes = None
    await session.flush()


async def request_password_reset(session: AsyncSession, *, email: str) -> None:
    """Cria token; tenta envio por Resend e fallback SMTP."""
    norm = _normalize_email(email)
    user = await session.scalar(select(User).where(User.email == norm))
    if user is None:
        return

    raw_token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(raw_token.encode()).hexdigest()
    s = get_settings()
    expires = datetime.now(UTC) + timedelta(minutes=s.password_reset_token_expire_minutes)

    row = PasswordResetToken(
        user_id=user.id,
        token_hash=token_hash,
        expires_at=expires,
    )
    session.add(row)
    await session.flush()

    reset_url = f"{s.public_app_url.rstrip('/')}/redefinir-senha?token={raw_token}"

    try:
        sent = await send_reset_via_resend(to_email=user.email, reset_url=reset_url)
        if sent:
            return
    except Exception:
        logger.exception(
            "Falha ao enviar e-mail de recuperação (Resend); URL para suporte: %s",
            reset_url,
        )

    try:
        sent = await send_reset_via_smtp(to_email=user.email, reset_url=reset_url)
        if sent:
            return
    except Exception:
        logger.exception(
            "Falha ao enviar e-mail de recuperação (SMTP); URL para suporte: %s",
            reset_url,
        )

    logger.warning(
        "Recuperação de senha sem envio activo (Resend/SMTP); URL para suporte: %s",
        reset_url,
    )


async def reset_password(session: AsyncSession, *, token: str, new_password: str) -> None:
    token_hash = hashlib.sha256(token.encode()).hexdigest()
    row = await session.scalar(
        select(PasswordResetToken).where(PasswordResetToken.token_hash == token_hash)
    )
    if row is None:
        raise ValueError("Token inválido.")
    now = datetime.now(UTC)
    if row.used_at is not None:
        raise ValueError("Token já utilizado.")
    if row.expires_at < now:
        raise ValueError("Token expirado.")

    user = await session.get(User, row.user_id)
    if user is None:
        raise ValueError("Utilizador não encontrado.")

    user.password_hash = hash_password(new_password)
    row.used_at = now
