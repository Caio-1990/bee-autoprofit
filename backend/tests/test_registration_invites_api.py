"""Convites de registo e regras de superadmin/CNPJ."""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from httpx import ASGITransport, AsyncClient

from bee_autoprofit.api import deps
from bee_autoprofit.config import get_settings
from bee_autoprofit.infrastructure.models.user import User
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
async def test_superadmin_invite_requires_auth(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SUPERADMIN_SECRET", "")
    get_settings.cache_clear()
    app = create_app()

    async def _fake_db():
        yield object()

    app.dependency_overrides[deps.get_db] = _fake_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        r = await client.post(
            "/api/v1/superadmin/registration-invites",
            json={
                "tenant_name": "Loja Teste",
                "tenant_cnpj": "04.252.011/0001-10",
                "email": "novo@exemplo.com",
            },
        )
    assert r.status_code == 401


def _fake_user(*, is_superadmin: bool) -> User:
    return User(
        id=uuid4(),
        tenant_id=uuid4(),
        email="dev@exemplo.com",
        password_hash="x",
        role="admin",
        vehicle_scope="all",
        permission_overrides=None,
        is_active=True,
        is_superadmin=is_superadmin,
        force_2fa_setup=False,
    )


@pytest.mark.asyncio
async def test_superadmin_invite_403_without_superadmin_capability(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("SUPERADMIN_SECRET", "")
    get_settings.cache_clear()
    app = create_app()

    async def _fake_db():
        yield object()

    app.dependency_overrides[deps.get_db] = _fake_db
    app.dependency_overrides[deps.get_current_user] = lambda: _fake_user(is_superadmin=False)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        r = await client.post(
            "/api/v1/superadmin/registration-invites",
            json={
                "tenant_name": "Loja Teste",
                "tenant_cnpj": "04.252.011/0001-10",
                "email": "novo@exemplo.com",
            },
        )
    assert r.status_code == 403


@pytest.mark.asyncio
async def test_superadmin_invite_403_wrong_optional_secret(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SUPERADMIN_SECRET", "segredo-correto")
    get_settings.cache_clear()
    app = create_app()

    async def _fake_db():
        yield object()

    app.dependency_overrides[deps.get_db] = _fake_db
    app.dependency_overrides[deps.get_current_user] = lambda: _fake_user(is_superadmin=True)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        r = await client.post(
            "/api/v1/superadmin/registration-invites",
            headers={"X-Bee-Superadmin-Secret": "errado"},
            json={
                "tenant_name": "Loja Teste",
                "tenant_cnpj": "04.252.011/0001-10",
                "email": "novo@exemplo.com",
            },
        )
    assert r.status_code == 403


@pytest.mark.asyncio
async def test_superadmin_invite_201_when_superadmin_ok(monkeypatch: pytest.MonkeyPatch) -> None:
    from bee_autoprofit.application import auth_service

    monkeypatch.setenv("SUPERADMIN_SECRET", "")
    get_settings.cache_clear()
    app = create_app()

    async def _fake_db():
        yield object()

    async def _fake_create_registration_invite(
        session,
        *,
        tenant_name: str,
        tenant_cnpj: str,
        email: str,
        expires_in_days: int,
        note: str | None,
    ):
        assert tenant_name == "Loja Piloto"
        assert tenant_cnpj == "04252011000110"
        assert email == "cliente@exemplo.com"
        assert expires_in_days == 14
        assert note == "piloto"
        return "tok123", datetime(2099, 1, 1, tzinfo=UTC)

    monkeypatch.setattr(
        auth_service,
        "create_registration_invite",
        _fake_create_registration_invite,
    )
    app.dependency_overrides[deps.get_db] = _fake_db
    app.dependency_overrides[deps.get_current_user] = lambda: _fake_user(is_superadmin=True)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        r = await client.post(
            "/api/v1/superadmin/registration-invites",
            json={
                "tenant_name": "Loja Piloto",
                "tenant_cnpj": "04.252.011/0001-10",
                "email": "cliente@exemplo.com",
                "note": "piloto",
            },
        )
    assert r.status_code == 201
    payload = r.json()
    assert payload["invite_token"] == "tok123"
    assert payload["tenant_name"] == "Loja Piloto"
    assert payload["tenant_cnpj"] == "04252011000110"
    assert payload["email"] == "cliente@exemplo.com"


@pytest.mark.asyncio
async def test_superadmin_invite_422_invalid_cnpj(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SUPERADMIN_SECRET", "")
    get_settings.cache_clear()
    app = create_app()

    async def _fake_db():
        yield object()

    app.dependency_overrides[deps.get_db] = _fake_db
    app.dependency_overrides[deps.get_current_user] = lambda: _fake_user(is_superadmin=True)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        r = await client.post(
            "/api/v1/superadmin/registration-invites",
            json={
                "tenant_name": "Loja Teste",
                "tenant_cnpj": "123",
                "email": "novo@exemplo.com",
            },
        )
    assert r.status_code == 422


@pytest.mark.asyncio
async def test_register_409_when_cnpj_already_exists(monkeypatch: pytest.MonkeyPatch) -> None:
    from bee_autoprofit.application import auth_service

    monkeypatch.setenv("REGISTRATION_REQUIRES_INVITE", "false")
    get_settings.cache_clear()
    app = create_app()

    async def _fake_register(*args, **kwargs):
        raise ValueError("Este CNPJ já está registado.")

    monkeypatch.setattr(auth_service, "register_tenant_and_admin", _fake_register)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        r = await client.post(
            "/api/v1/auth/register",
            json={
                "tenant_name": "Loja Teste",
                "cnpj": "04.252.011/0001-10",
                "email": "novo@exemplo.com",
                "password": "senha-forte-123",
            },
        )
    assert r.status_code == 409


@pytest.mark.asyncio
async def test_register_400_when_invite_cnpj_is_different(monkeypatch: pytest.MonkeyPatch) -> None:
    from bee_autoprofit.application import auth_service

    monkeypatch.setenv("REGISTRATION_REQUIRES_INVITE", "true")
    get_settings.cache_clear()
    app = create_app()

    async def _fake_register(*args, **kwargs):
        raise ValueError("Este convite foi emitido para outro CNPJ.")

    monkeypatch.setattr(auth_service, "register_tenant_and_admin", _fake_register)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        r = await client.post(
            "/api/v1/auth/register",
            json={
                "tenant_name": "Loja Teste",
                "cnpj": "04.252.011/0001-10",
                "email": "novo@exemplo.com",
                "password": "senha-forte-123",
                "invite_token": "token-exemplo",
            },
        )
    assert r.status_code == 400


@pytest.mark.asyncio
async def test_superadmin_invite_409_on_duplicate_email(monkeypatch: pytest.MonkeyPatch) -> None:
    from bee_autoprofit.application import auth_service

    monkeypatch.setenv("SUPERADMIN_SECRET", "")
    get_settings.cache_clear()
    app = create_app()

    async def _fake_db():
        yield object()

    async def _fake_create_registration_invite(*args, **kwargs):
        raise ValueError("Este e-mail já está registado.")

    monkeypatch.setattr(
        auth_service,
        "create_registration_invite",
        _fake_create_registration_invite,
    )
    app.dependency_overrides[deps.get_db] = _fake_db
    app.dependency_overrides[deps.get_current_user] = lambda: _fake_user(is_superadmin=True)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        r = await client.post(
            "/api/v1/superadmin/registration-invites",
            json={
                "tenant_name": "Loja Teste",
                "tenant_cnpj": "04.252.011/0001-10",
                "email": "novo@exemplo.com",
            },
        )
    assert r.status_code == 409

