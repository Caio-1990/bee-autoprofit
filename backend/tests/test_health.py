import pytest
from httpx import ASGITransport, AsyncClient

from bee_autoprofit.main import create_app


@pytest.mark.asyncio
async def test_health_ok(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("DATABASE_URL", raising=False)
    app = create_app()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        r = await client.get("/api/v1/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


@pytest.mark.asyncio
async def test_ready_without_database_url(monkeypatch: pytest.MonkeyPatch) -> None:
    """Sem DATABASE_URL nem DB_* — evita ler backend/.env do disco (pode ter credenciais reais)."""
    from bee_autoprofit.config import Settings

    def _settings_offline() -> Settings:
        return Settings.model_construct(
            database_url=None,
            app_name="Bee AutoProfit API",
            app_env="development",
            api_v1_prefix="/api/v1",
            db_user=None,
            db_password=None,
            db_host=None,
            db_port=5432,
            db_name=None,
        )

    monkeypatch.setattr("bee_autoprofit.main.get_settings", _settings_offline)
    monkeypatch.setattr("bee_autoprofit.api.routes.health.get_settings", _settings_offline)
    app = create_app()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        r = await client.get("/api/v1/ready")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "degraded"
    assert body["database"] == "not_configured"
