"""Convites de registo e modo público (sem alterar backend/.env)."""

import pytest
from httpx import ASGITransport, AsyncClient

from bee_autoprofit.config import get_settings
from bee_autoprofit.main import create_app


@pytest.mark.asyncio
async def test_registration_status_default_false(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("REGISTRATION_REQUIRES_INVITE", "false")
    get_settings.cache_clear()
    app = create_app()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        r = await client.get("/api/v1/auth/registration-status")
    assert r.status_code == 200
    assert r.json() == {"requires_invite": False}


@pytest.mark.asyncio
async def test_registration_status_true_when_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("REGISTRATION_REQUIRES_INVITE", "true")
    get_settings.cache_clear()
    app = create_app()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        r = await client.get("/api/v1/auth/registration-status")
    assert r.status_code == 200
    assert r.json() == {"requires_invite": True}


@pytest.mark.asyncio
async def test_superadmin_invite_503_when_secret_not_configured(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("SUPERADMIN_SECRET", "")
    monkeypatch.setenv("REGISTRATION_REQUIRES_INVITE", "false")
    get_settings.cache_clear()
    app = create_app()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        r = await client.post(
            "/api/v1/superadmin/registration-invites",
            headers={"X-Bee-Superadmin-Secret": "qualquer"},
            json={"email": "novo@exemplo.com"},
        )
    assert r.status_code == 503
    assert "SUPERADMIN_SECRET" in r.json().get("detail", "")


@pytest.mark.asyncio
async def test_superadmin_invite_403_wrong_secret(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SUPERADMIN_SECRET", "segredo-correto")
    monkeypatch.setenv("REGISTRATION_REQUIRES_INVITE", "false")
    get_settings.cache_clear()
    app = create_app()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        r = await client.post(
            "/api/v1/superadmin/registration-invites",
            headers={"X-Bee-Superadmin-Secret": "errado"},
            json={"email": "novo@exemplo.com"},
        )
    assert r.status_code == 403
