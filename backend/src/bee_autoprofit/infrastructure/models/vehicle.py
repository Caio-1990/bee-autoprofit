import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, ForeignKey, Integer, Numeric, String, Text, Uuid, text
from sqlalchemy.orm import Mapped, mapped_column

from bee_autoprofit.domain.vehicle_state import VehicleState
from bee_autoprofit.infrastructure.db import Base


class Vehicle(Base):
    __tablename__ = "vehicles"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    brand: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    model: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    model_year: Mapped[int | None] = mapped_column(Integer, nullable=True)
    plate: Mapped[str | None] = mapped_column(String(32), nullable=True, index=True)
    purchase_amount: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    planned_sale_price: Mapped[Decimal | None] = mapped_column(Numeric(10, 2), nullable=True)
    min_sale_margin_percent: Mapped[Decimal] = mapped_column(
        Numeric(5, 2),
        nullable=False,
        default=Decimal("5.00"),
        server_default=text("5.00"),
    )
    state: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default=VehicleState.rascunho.value,
    )
    stock_start_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    assigned_user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    external_reference: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    imported_from: Mapped[str | None] = mapped_column(String(32), nullable=True, index=True)
    last_import_sync: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    mileage_km: Mapped[int | None] = mapped_column(Integer, nullable=True)
    color: Mapped[str | None] = mapped_column(String(64), nullable=True)
    fuel_type: Mapped[str | None] = mapped_column(String(48), nullable=True)
    transmission: Mapped[str | None] = mapped_column(String(48), nullable=True)
    # Épico J: referência FIPE (manual ou copiada de consulta); não substitui decisão operacional.
    fipe_codigo: Mapped[str | None] = mapped_column(String(16), nullable=True)
    reference_fipe_price: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    fipe_reference_month: Mapped[str | None] = mapped_column(String(80), nullable=True)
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
