import re
import sys
from enum import StrEnum
from functools import lru_cache
from pathlib import Path
from typing import Self
from urllib.parse import quote_plus, urlparse

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# backend/.env — funciona mesmo quando o cwd não é a pasta backend (ex.: alembic, IDEs)
_BACKEND_ROOT = Path(__file__).resolve().parents[2]
_ENV_FILE = _BACKEND_ROOT / ".env"


class DatabaseAsyncDriver(StrEnum):
    """Motor async SQLAlchemy para PostgreSQL."""

    asyncpg = "asyncpg"
    psycopg_async = "psycopg_async"


class FipeProvider(StrEnum):
    """Fornecedor de dados FIPE na API pública."""

    brasilapi = "brasilapi"
    parallelum = "parallelum"


def _default_async_driver() -> DatabaseAsyncDriver:
    # No Windows, asyncpg costuma dar timeout em Postgres local;
    # psycopg_async costuma ser mais fiável.
    if sys.platform == "win32":
        return DatabaseAsyncDriver.psycopg_async
    return DatabaseAsyncDriver.asyncpg


def _default_database_ssl_disable() -> bool:
    # Postgres local típico sem SSL; em cloud definir
    # DATABASE_SSL_DISABLE=false explicitamente.
    return sys.platform == "win32"


def _normalize_localhost_in_pg_url(url: str) -> str:
    """
    asyncpg + Windows: `localhost` pode resolver para ::1 enquanto o Postgres
    escuta só em 127.0.0.1, resultando em timeout na ligação.
    """
    url = re.sub(r"@localhost(?=[:/])", "@127.0.0.1", url)
    return re.sub(r"@::1(?=[:/])", "@127.0.0.1", url)


def database_target_for_log(url: str | None) -> str:
    """Host, porta e base de dados sem credenciais (útil em logs de arranque)."""
    if not url:
        return "(sem DATABASE_URL)"
    normalized = re.sub(r"^postgresql\+[^:@]+://", "postgresql://", url, count=1)
    parsed = urlparse(normalized)
    host = parsed.hostname or "?"
    port = parsed.port or 5432
    db = (parsed.path or "").lstrip("/") or "?"
    return f"{host}:{port}/{db}"


def _align_url_scheme_with_driver(url: str, driver: DatabaseAsyncDriver) -> str:
    if driver == DatabaseAsyncDriver.psycopg_async and url.startswith("postgresql+asyncpg://"):
        return "postgresql+psycopg_async://" + url.split("://", 1)[1]
    if driver == DatabaseAsyncDriver.asyncpg and url.startswith("postgresql+psycopg_async://"):
        return "postgresql+asyncpg://" + url.split("://", 1)[1]
    return url


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(_ENV_FILE) if _ENV_FILE.is_file() else None,
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Bee AutoProfit API"
    app_env: str = "development"
    # Diagnóstico em respostas 503 e logs; mapeia `DEBUG` no .env
    debug: bool = False
    api_v1_prefix: str = "/api/v1"

    # CORS (SPA React em dev/preview). Lista separada por vírgulas; vazio = sem CORS extra.
    cors_origins: str = (
        "http://127.0.0.1:5173,http://localhost:5173,"
        "http://127.0.0.1:4173,http://localhost:4173"
    )

    # Opção A: URL completa (recomendado em produção)
    # postgresql+asyncpg://user:pass@host:5432/db  (codificar caracteres especiais na senha)
    database_url: str | None = None

    # Opção B: variáveis separadas (mais legível em dev; senha com @, :, etc. é escapada abaixo)
    db_user: str | None = None
    db_password: str | None = None
    db_host: str | None = None
    db_port: int = 5432
    db_name: str | None = None

    # Windows: por defeito psycopg_async + ssl desativado.
    # Override: DATABASE_ASYNC_DRIVER / DATABASE_SSL_DISABLE.
    database_async_driver: DatabaseAsyncDriver = Field(default_factory=_default_async_driver)
    database_ssl_disable: bool = Field(default_factory=_default_database_ssl_disable)
    database_connect_timeout_seconds: int = 30
    # Pool async (por processo uvicorn). Em Postgres com max_connections baixo ou vários
    # clientes (DBeaver, outro uvicorn, --reload), reduza pool_size / max_overflow.
    database_pool_size: int = Field(default=3, ge=1, le=50)
    database_max_overflow: int = Field(default=5, ge=0, le=50)

    # JWT (Épico B) — definir JWT_SECRET_KEY em produção
    jwt_secret_key: str = "dev-only-change-me"
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 60 * 24 * 7  # 7 dias
    # JWT curto após palavra-passe correcta quando o utilizador tem 2FA ativo (minutos).
    jwt_2fa_pending_expire_minutes: int = 10

    # Reset de senha: expiração do token e URL base para link em e-mails (opcional)
    password_reset_token_expire_minutes: int = 60
    # URL pública do SPA (links em e-mails, convites). Em dev com Vite use a porta 5173.
    public_app_url: str = "http://127.0.0.1:5173"

    # Registo de novas lojas: true = só com convite (emitido com SUPERADMIN_SECRET).
    registration_requires_invite: bool = False
    # Header `X-Bee-Superadmin-Secret` para `POST .../superadmin/registration-invites`.
    superadmin_secret: str | None = None

    @field_validator("superadmin_secret", mode="before")
    @classmethod
    def superadmin_secret_empty_as_none(cls, v: object) -> str | None:
        if v is None:
            return None
        if isinstance(v, str):
            s = v.strip()
            return s if s else None
        return str(v)

    # Resend (https://resend.com) — opcional; se definido, envia e-mail real no reset de senha.
    resend_api_key: str | None = None

    @field_validator("resend_api_key", mode="before")
    @classmethod
    def resend_api_key_empty_as_none(cls, v: object) -> str | None:
        if v is None:
            return None
        if isinstance(v, str):
            s = v.strip()
            return s if s else None
        return str(v)

    # SMTP opcional (se vazio, reset só regista em log em desenvolvimento)
    smtp_host: str | None = None
    smtp_port: int = 587
    smtp_user: str | None = None
    smtp_password: str | None = None
    mail_from: str | None = None

    # FIPE: Parallelum (fipe.online / fipe.parallelum.com.br v2) por defeito — evita bloqueios
    # do site oficial na cadeia BrasilAPI → fipe.org. Alternativa: FIPE_PROVIDER=brasilapi
    fipe_provider: FipeProvider = FipeProvider.parallelum
    brasilapi_base_url: str = "https://brasilapi.com.br"
    parallelum_fipe_base_url: str = "https://fipe.parallelum.com.br/api/v2"
    # Opcional: token de subscrição fipe.online (maior quota / ilimitado).
    fipe_parallelum_subscription_token: str | None = None
    # Limite de variantes (anos/combustível) por consulta de preço por código FIPE ou por modelo.
    fipe_parallelum_max_variants_per_fipe_lookup: int = 40
    brasilapi_timeout_seconds: float = 25.0
    http_user_agent: str = "bee-autoprofit/0.1 (Bee AutoProfit; +https://github.com)"
    # 0 = desativa cache FIPE (útil em testes sem PostgreSQL)
    fipe_cache_ttl_seconds: int = 86400

    # Revendamais (Épico T): job diário de importação XML
    revendamais_scheduler_enabled: bool = True
    revendamais_cron_hour: int = 6
    revendamais_cron_minute: int = 0
    revendamais_cron_timezone: str = "America/Sao_Paulo"

    # ARQ + Redis (importação manual em background)
    redis_host: str = "127.0.0.1"
    redis_port: int = 6379
    redis_db: int = 0

    @model_validator(mode="after")
    def assemble_database_url(self) -> Self:
        driver = self.database_async_driver
        scheme = (
            "postgresql+psycopg_async"
            if driver == DatabaseAsyncDriver.psycopg_async
            else "postgresql+asyncpg"
        )

        if self.database_url:
            url = _normalize_localhost_in_pg_url(self.database_url)
            self.database_url = _align_url_scheme_with_driver(url, driver)
            return self

        if self.db_user and self.db_password is not None and self.db_host and self.db_name:
            host = self.db_host
            if host in ("localhost", "::1"):
                host = "127.0.0.1"
            user = quote_plus(self.db_user)
            password = quote_plus(self.db_password)
            self.database_url = (
                f"{scheme}://{user}:{password}@{host}:{self.db_port}/{self.db_name}"
            )
        if self.database_url:
            self.database_url = _normalize_localhost_in_pg_url(self.database_url)
            self.database_url = _align_url_scheme_with_driver(self.database_url, driver)
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
