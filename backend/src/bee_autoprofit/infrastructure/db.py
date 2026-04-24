from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

from sqlalchemy.ext.asyncio import (
    AsyncConnection,
    AsyncEngine,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from bee_autoprofit.config import get_settings


class Base(DeclarativeBase):
    pass


_engine: AsyncEngine | None = None
_session_factory: async_sessionmaker[Any] | None = None


def _connect_args(url: str, timeout_sec: int, ssl_disable: bool) -> dict[str, object]:
    if url.startswith("postgresql+psycopg_async"):
        args: dict[str, object] = {"connect_timeout": timeout_sec}
        if ssl_disable:
            args["sslmode"] = "disable"
        return args
    args = {"timeout": timeout_sec}
    if ssl_disable:
        args["ssl"] = False
    return args


def get_engine() -> AsyncEngine:
    global _engine
    if _engine is None:
        settings = get_settings()
        url = settings.database_url
        if not url:
            raise RuntimeError("DATABASE_URL não configurada")
        connect_args = _connect_args(
            url,
            settings.database_connect_timeout_seconds,
            settings.database_ssl_disable,
        )
        _engine = create_async_engine(
            url,
            echo=settings.app_env == "development",
            connect_args=connect_args,
            pool_size=settings.database_pool_size,
            max_overflow=settings.database_max_overflow,
            # Revalida a ligação (útil com túnel SSH / rede intermitente).
            pool_pre_ping=True,
        )
    return _engine


def get_session_factory() -> async_sessionmaker[Any]:
    global _session_factory
    if _session_factory is None:
        _session_factory = async_sessionmaker(get_engine(), expire_on_commit=False)
    return _session_factory


async def dispose_engine() -> None:
    global _engine, _session_factory
    if _engine is not None:
        await _engine.dispose()
        _engine = None
        _session_factory = None


@asynccontextmanager
async def tenant_connection(
    tenant_id: str,
) -> AsyncIterator[AsyncConnection]:
    """Abre uma conexão e define o contexto RLS (SET LOCAL) para o tenant."""
    from sqlalchemy import text

    engine = get_engine()
    async with engine.connect() as conn:
        await conn.execute(
            text("SELECT set_config('app.current_tenant_id', :tid, true)"),
            {"tid": tenant_id},
        )
        yield conn
