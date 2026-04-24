"""Convites de registo de loja (superadmin).

Revision ID: 20250427_0010
Revises: 20250426_0009
Create Date: 2026-04-27

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "20250427_0010"
down_revision: Union[str, Sequence[str], None] = "20250426_0009"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "registration_invites",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("email", sa.String(320), nullable=False),
        sa.Column("token_hash", sa.String(64), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("note", sa.String(500), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )
    op.create_index("ix_registration_invites_email", "registration_invites", ["email"])
    op.create_index(
        "ix_registration_invites_token_hash",
        "registration_invites",
        ["token_hash"],
        unique=True,
    )


def downgrade() -> None:
    op.drop_index("ix_registration_invites_token_hash", table_name="registration_invites")
    op.drop_index("ix_registration_invites_email", table_name="registration_invites")
    op.drop_table("registration_invites")
