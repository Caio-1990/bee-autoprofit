"""Convites de utilizador por loja (admin → funcionário).

Revision ID: 20260424_0014
Revises: 20260422_0013
Create Date: 2026-04-24

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision: str = "20260424_0014"
down_revision: Union[str, Sequence[str], None] = "20260422_0013"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "tenant_user_invites",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", sa.Uuid(as_uuid=True), sa.ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False),
        sa.Column("email", sa.String(length=320), nullable=False),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("invited_by_user_id", sa.Uuid(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("role", sa.String(length=32), nullable=False),
        sa.Column("vehicle_scope", sa.String(length=16), nullable=False, server_default="all"),
        sa.Column("permission_overrides", JSONB(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("note", sa.Text(), nullable=True),
    )
    op.create_index("ix_tenant_user_invites_tenant_id", "tenant_user_invites", ["tenant_id"])
    op.create_index("ix_tenant_user_invites_email", "tenant_user_invites", ["email"])
    op.create_index("ix_tenant_user_invites_token_hash", "tenant_user_invites", ["token_hash"], unique=True)
    op.create_index(
        "uq_tenant_user_invites_open_email",
        "tenant_user_invites",
        ["tenant_id", "email"],
        unique=True,
        postgresql_where=sa.text("used_at IS NULL"),
    )


def downgrade() -> None:
    op.drop_index("uq_tenant_user_invites_open_email", table_name="tenant_user_invites")
    op.drop_index("ix_tenant_user_invites_token_hash", table_name="tenant_user_invites")
    op.drop_index("ix_tenant_user_invites_email", table_name="tenant_user_invites")
    op.drop_index("ix_tenant_user_invites_tenant_id", table_name="tenant_user_invites")
    op.drop_table("tenant_user_invites")
