"""Cache HTTP da BrasilAPI (FIPE) — dados públicos, sem RLS por tenant."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, String, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from bee_autoprofit.infrastructure.db import Base


class FipeApiCache(Base):
    __tablename__ = "fipe_api_cache"

    cache_key: Mapped[str] = mapped_column(String(512), primary_key=True)
    payload_json: Mapped[dict] = mapped_column(JSONB, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("now()"),
    )
