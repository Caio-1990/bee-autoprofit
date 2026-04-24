"""Testes unitários de hash e JWT (sem base de dados)."""

import uuid

import pytest

from bee_autoprofit.config import get_settings
from bee_autoprofit.infrastructure.security import (
    TOKEN_USE_2FA_PENDING,
    TOKEN_USE_ACCESS,
    create_access_token,
    create_two_fa_pending_token,
    decode_access_token,
    hash_password,
    verify_password,
)


def test_password_hash_roundtrip() -> None:
    h = hash_password("segredo-forte-123")
    assert verify_password("segredo-forte-123", h)
    assert not verify_password("outra", h)


def test_jwt_roundtrip(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("JWT_SECRET_KEY", "k" * 48)
    get_settings.cache_clear()
    tid = uuid.uuid4()
    uid = uuid.uuid4()
    token = create_access_token(
        subject_user_id=uid,
        tenant_id=tid,
        email="a@b.com",
        role="admin",
    )
    payload = decode_access_token(token)
    assert payload["sub"] == str(uid)
    assert payload["tenant_id"] == str(tid)
    assert payload["email"] == "a@b.com"
    assert payload["role"] == "admin"
    assert payload.get("token_use") == TOKEN_USE_ACCESS


def test_two_fa_pending_jwt(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("JWT_SECRET_KEY", "k" * 48)
    get_settings.cache_clear()
    uid = uuid.uuid4()
    tok = create_two_fa_pending_token(subject_user_id=uid)
    payload = decode_access_token(tok)
    assert payload["sub"] == str(uid)
    assert payload.get("token_use") == TOKEN_USE_2FA_PENDING
    assert "tenant_id" not in payload
