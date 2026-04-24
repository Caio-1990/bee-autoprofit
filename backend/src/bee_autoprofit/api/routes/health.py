from typing import Any

from fastapi import APIRouter
from sqlalchemy import text

from bee_autoprofit.config import get_settings

router = APIRouter(tags=["health"])


@router.get("/health")
async def health() -> dict[str, str]:
    """Liveness — não depende de serviços externos."""
    return {"status": "ok"}


@router.get("/ready")
async def ready() -> dict[str, Any]:
    """Readiness — verifica PostgreSQL se DATABASE_URL estiver definida."""
    settings = get_settings()
    if not settings.database_url:
        return {"status": "degraded", "database": "not_configured"}

    from bee_autoprofit.infrastructure.db import get_engine

    try:
        engine = get_engine()
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
    except Exception as e:  # noqa: BLE001 — readiness deve reportar falha
        return {"status": "unready", "database": "error", "detail": str(e)[:200]}

    return {"status": "ready", "database": "ok"}
