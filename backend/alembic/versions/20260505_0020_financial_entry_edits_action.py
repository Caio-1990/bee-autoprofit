"""Acao de auditoria em financial_entry_edits.

Revision ID: 20260505_0020
Revises: 20260505_0019
Create Date: 2026-05-05

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "20260505_0020"
down_revision: Union[str, Sequence[str], None] = "20260505_0019"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "financial_entry_edits",
        sa.Column("action", sa.Text(), nullable=False, server_default=sa.text("'edited'")),
    )


def downgrade() -> None:
    op.drop_column("financial_entry_edits", "action")
