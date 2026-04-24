"""RBAC: vehicle_scope e permission_overrides (JSONB).

Revision ID: 20250420_0003
Revises: 20250419_0002
Create Date: 2026-04-20

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision: str = "20250420_0003"
down_revision: Union[str, Sequence[str], None] = "20250419_0002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("vehicle_scope", sa.String(16), nullable=False, server_default="all"),
    )
    op.add_column(
        "users",
        sa.Column("permission_overrides", JSONB(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("users", "permission_overrides")
    op.drop_column("users", "vehicle_scope")
