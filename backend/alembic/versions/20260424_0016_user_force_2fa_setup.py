"""Flag force_2fa_setup em users (onboarding 2FA obrigatório).

Revision ID: 20260424_0016
Revises: 20260424_0015
Create Date: 2026-04-24

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "20260424_0016"
down_revision: Union[str, Sequence[str], None] = "20260424_0015"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("force_2fa_setup", sa.Boolean(), nullable=False, server_default=sa.text("false")),
    )
    op.alter_column("users", "force_2fa_setup", server_default=None)


def downgrade() -> None:
    op.drop_column("users", "force_2fa_setup")
