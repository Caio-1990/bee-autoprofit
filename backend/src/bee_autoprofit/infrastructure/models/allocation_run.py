from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, ForeignKey, Integer, Numeric, UniqueConstraint, Uuid, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from bee_autoprofit.infrastructure.db import Base


class AllocationRun(Base):
    """Execução idempotente de rateio por (tenant, ano, mês)."""

    __tablename__ = "allocation_runs"
    __table_args__ = (
        UniqueConstraint("tenant_id", "calendar_year", "calendar_month", name="uq_allocation_run_period"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    calendar_year: Mapped[int] = mapped_column(Integer, nullable=False)
    calendar_month: Mapped[int] = mapped_column(Integer, nullable=False)
    total_shop_costs: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    total_eligible_vehicle_days: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("now()"),
    )
    created_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    lines: Mapped[list["AllocationLine"]] = relationship(
        "AllocationLine",
        back_populates="run",
        cascade="all, delete-orphan",
    )
