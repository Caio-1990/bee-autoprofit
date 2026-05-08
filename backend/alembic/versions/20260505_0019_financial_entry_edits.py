"""Auditoria de edições em lançamentos financeiros.

Revision ID: 20260505_0019
Revises: 20260421_0012
Create Date: 2026-05-05

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "20260505_0019"
down_revision: Union[str, Sequence[str], None] = "20260504_0018"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "financial_entry_edits",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column(
            "financial_entry_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("financial_entries.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "edited_by_user_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "tenant_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("tenants.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("edited_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("changes_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
    )
    op.create_index(
        "ix_financial_entry_edits_financial_entry_id",
        "financial_entry_edits",
        ["financial_entry_id"],
    )
    op.create_index(
        "ix_financial_entry_edits_edited_by_user_id",
        "financial_entry_edits",
        ["edited_by_user_id"],
    )
    op.create_index("ix_financial_entry_edits_tenant_id", "financial_entry_edits", ["tenant_id"])

    op.execute(sa.text("ALTER TABLE financial_entry_edits ENABLE ROW LEVEL SECURITY"))
    op.execute(
        sa.text(
            """
            CREATE POLICY tenant_isolation ON financial_entry_edits
            FOR ALL
            USING (tenant_id = current_setting('app.current_tenant_id', true)::uuid)
            WITH CHECK (tenant_id = current_setting('app.current_tenant_id', true)::uuid)
            """
        )
    )


def downgrade() -> None:
    op.execute(sa.text("DROP POLICY IF EXISTS tenant_isolation ON financial_entry_edits"))
    op.execute(sa.text("ALTER TABLE financial_entry_edits DISABLE ROW LEVEL SECURITY"))
    op.drop_index("ix_financial_entry_edits_tenant_id", table_name="financial_entry_edits")
    op.drop_index("ix_financial_entry_edits_edited_by_user_id", table_name="financial_entry_edits")
    op.drop_index("ix_financial_entry_edits_financial_entry_id", table_name="financial_entry_edits")
    op.drop_table("financial_entry_edits")
