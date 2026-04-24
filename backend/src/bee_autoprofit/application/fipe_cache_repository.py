"""Leitura/escrita do cache FIPE (PostgreSQL)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from bee_autoprofit.infrastructure.models.fipe_api_cache import FipeApiCache


def _utcnow() -> datetime:
    return datetime.now(UTC)


async def get_payload_if_valid(session: AsyncSession, cache_key: str) -> Any | None:
    r = await session.execute(select(FipeApiCache).where(FipeApiCache.cache_key == cache_key))
    row = r.scalar_one_or_none()
    if row is None or row.expires_at <= _utcnow():
        return None
    return row.payload_json


async def set_payload(
    session: AsyncSession,
    *,
    cache_key: str,
    payload: Any,
    ttl_seconds: int,
) -> None:
    exp = _utcnow() + timedelta(seconds=max(1, ttl_seconds))
    r = await session.execute(select(FipeApiCache).where(FipeApiCache.cache_key == cache_key))
    row = r.scalar_one_or_none()
    if row is not None:
        row.payload_json = payload
        row.expires_at = exp
    else:
        session.add(FipeApiCache(cache_key=cache_key, payload_json=payload, expires_at=exp))
    await session.flush()
