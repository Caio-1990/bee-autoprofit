"""Parcelamento e recorrência em financial_entries (série pai/filhos).

Revision ID: 20250428_0011
Revises: 20250427_0010
Create Date: 2026-04-28

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "20250428_0011"
down_revision: Union[str, Sequence[str], None] = "20250427_0010"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "financial_entries",
        sa.Column(
            "series_kind",
            sa.String(24),
            nullable=False,
            server_default="pontual",
        ),
    )
    op.add_column(
        "financial_entries",
        sa.Column("parent_entry_id", sa.Uuid(as_uuid=True), nullable=True),
    )
    op.add_column("financial_entries", sa.Column("installment_index", sa.Integer(), nullable=True))
    op.add_column("financial_entries", sa.Column("installment_total", sa.Integer(), nullable=True))
    op.create_index("ix_financial_entries_parent_entry_id", "financial_entries", ["parent_entry_id"])
    op.create_foreign_key(
        "fk_financial_entries_parent_entry",
        "financial_entries",
        "financial_entries",
        ["parent_entry_id"],
        ["id"],
        ondelete="CASCADE",
    )


def downgrade() -> None:
    op.drop_constraint("fk_financial_entries_parent_entry", "financial_entries", type_="foreignkey")
    op.drop_index("ix_financial_entries_parent_entry_id", table_name="financial_entries")
    op.drop_column("financial_entries", "installment_total")
    op.drop_column("financial_entries", "installment_index")
    op.drop_column("financial_entries", "parent_entry_id")
    op.drop_column("financial_entries", "series_kind")
