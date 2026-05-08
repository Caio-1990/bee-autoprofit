from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Numeric, String, Uuid, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from bee_autoprofit.infrastructure.db import Base

if TYPE_CHECKING:
    from bee_autoprofit.infrastructure.models.employee import Employee


class SalespersonConfig(Base):
    __tablename__ = "salesperson_config"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    employee_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("employees.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    commission_type: Mapped[str] = mapped_column(String(24), nullable=False)
    commission_rate: Mapped[Decimal | None] = mapped_column(Numeric(6, 2), nullable=True)
    commission_fixed_value: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    monthly_sales_target: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("now()"),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("now()"),
    )

    employee: Mapped["Employee"] = relationship("Employee", back_populates="salesperson_config")
