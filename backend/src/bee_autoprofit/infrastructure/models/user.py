import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, String, Uuid, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from bee_autoprofit.domain.user_role import UserRole
from bee_autoprofit.infrastructure.db import Base


class User(Base):
    """
    Utilizador da loja.
    Sem RLS nesta tabela: o login precisa de resolver por e-mail sem tenant no contexto;
    o isolamento por tenant é aplicado na aplicação e nas restantes tabelas com RLS.
    """

    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    email: Mapped[str] = mapped_column(String(320), nullable=False, unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(32), nullable=False, default=UserRole.admin.value)
    # Âmbito de listagem de veículos (Épico C2); usado no Épico D com `assigned`.
    vehicle_scope: Mapped[str] = mapped_column(String(16), nullable=False, server_default="all")
    # Overrides ao mapa do perfil: {"vehicles.write": false, "finance.read": true}
    permission_overrides: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    is_superadmin: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    totp_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    totp_secret: Mapped[str | None] = mapped_column(String(64), nullable=True)
    totp_backup_codes_hashes: Mapped[list[str] | None] = mapped_column(JSONB, nullable=True)
    # Primeiro acesso: obrigar configuração TOTP antes de usar a app (desactivado após confirm).
    force_2fa_setup: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("now()"),
    )
