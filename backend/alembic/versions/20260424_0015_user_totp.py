"""Colunas TOTP (2FA) em users.

Revision ID: 20260424_0015
Revises: 20260424_0014
Create Date: 2026-04-24

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision: str = "20260424_0015"
down_revision: Union[str, Sequence[str], None] = "20260424_0014"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("totp_enabled", sa.Boolean(), nullable=False, server_default=sa.text("false")),
    )
    op.add_column("users", sa.Column("totp_secret", sa.String(length=64), nullable=True))
    op.add_column("users", sa.Column("totp_backup_codes_hashes", JSONB(), nullable=True))
    op.alter_column("users", "totp_enabled", server_default=None)


def downgrade() -> None:
    op.drop_column("users", "totp_backup_codes_hashes")
    op.drop_column("users", "totp_secret")
    op.drop_column("users", "totp_enabled")
