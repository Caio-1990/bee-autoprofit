from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Numeric, String, Text, Uuid, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from bee_autoprofit.infrastructure.db import Base

if TYPE_CHECKING:
    from bee_autoprofit.infrastructure.models.employee import Employee
    from bee_autoprofit.infrastructure.models.sale import Sale


class CommissionEntry(Base):
    """Comissão de vendedor por venda (valores congelados no fecho)."""

    __tablename__ = "commission_entries"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    sale_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("sales.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    salesperson_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("employees.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    sale_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    commission_type: Mapped[str] = mapped_column(String(24), nullable=False)
    commission_rate: Mapped[Decimal | None] = mapped_column(Numeric(6, 2), nullable=True)
    commission_fixed_value: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    commission_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    payment_status: Mapped[str] = mapped_column(String(16), nullable=False, index=True)
    paid_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("now()"),
        index=True,
    )

    sale: Mapped["Sale"] = relationship("Sale", back_populates="commission_entry")
    salesperson: Mapped["Employee"] = relationship("Employee")
