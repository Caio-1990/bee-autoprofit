"""Hash de palavras-passe e tokens JWT."""

from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

import jwt
from passlib.context import CryptContext

from bee_autoprofit.config import get_settings

TOKEN_USE_ACCESS = "access"
TOKEN_USE_2FA_PENDING = "2fa_pending"

_pwd_context = CryptContext(schemes=["argon2"], deprecated="auto")


def hash_password(plain: str) -> str:
    return _pwd_context.hash(plain)


def verify_password(plain: str, hashed: str) -> bool:
    return _pwd_context.verify(plain, hashed)


def create_access_token(
    *,
    subject_user_id: UUID,
    tenant_id: UUID,
    email: str,
    role: str,
) -> str:
    s = get_settings()
    now = datetime.now(UTC)
    expire = now + timedelta(minutes=s.jwt_access_token_expire_minutes)
    payload: dict[str, Any] = {
        "sub": str(subject_user_id),
        "tenant_id": str(tenant_id),
        "email": email,
        "role": role,
        "token_use": TOKEN_USE_ACCESS,
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
    }
    return jwt.encode(payload, s.jwt_secret_key, algorithm=s.jwt_algorithm)


def create_two_fa_pending_token(*, subject_user_id: UUID) -> str:
    """JWT de curta duração: só serve para POST /auth/login/2fa (não acede à API)."""
    s = get_settings()
    now = datetime.now(UTC)
    expire = now + timedelta(minutes=s.jwt_2fa_pending_expire_minutes)
    payload: dict[str, Any] = {
        "sub": str(subject_user_id),
        "token_use": TOKEN_USE_2FA_PENDING,
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
    }
    return jwt.encode(payload, s.jwt_secret_key, algorithm=s.jwt_algorithm)


def decode_access_token(token: str) -> dict[str, Any]:
    s = get_settings()
    return jwt.decode(token, s.jwt_secret_key, algorithms=[s.jwt_algorithm])
