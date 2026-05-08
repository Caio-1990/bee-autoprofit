"""Tabela commission_entries; vínculo venda–vendedor usa sales.employee_id existente.

Revision ID: 20260507_0024
Revises: 20260506_0023
Create Date: 2026-05-07

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "20260507_0024"
down_revision: Union[str, Sequence[str], None] = "20260506_0023"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _enable_rls(table: str) -> None:
    op.execute(sa.text(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY"))
    op.execute(
        sa.text(
            f"""
            CREATE POLICY tenant_isolation ON {table}
            FOR ALL
            USING (tenant_id = current_setting('app.current_tenant_id', true)::uuid)
            WITH CHECK (tenant_id = current_setting('app.current_tenant_id', true)::uuid)
            """
        )
    )


def _disable_rls(table: str) -> None:
    op.execute(sa.text(f"DROP POLICY IF EXISTS tenant_isolation ON {table}"))
    op.execute(sa.text(f"ALTER TABLE {table} DISABLE ROW LEVEL SECURITY"))


def upgrade() -> None:
    op.create_table(
        "commission_entries",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", sa.Uuid(as_uuid=True), sa.ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False),
        sa.Column(
            "sale_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("sales.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "salesperson_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("employees.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("sale_amount", sa.Numeric(precision=14, scale=2), nullable=False),
        sa.Column("commission_type", sa.String(length=24), nullable=False),
        sa.Column("commission_rate", sa.Numeric(precision=6, scale=2), nullable=True),
        sa.Column("commission_fixed_value", sa.Numeric(precision=14, scale=2), nullable=True),
        sa.Column("commission_amount", sa.Numeric(precision=14, scale=2), nullable=False),
        sa.Column("payment_status", sa.String(length=16), nullable=False),
        sa.Column("paid_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
    )
    op.create_index("ix_commission_entries_tenant_id", "commission_entries", ["tenant_id"])
    op.create_index("ix_commission_entries_sale_id", "commission_entries", ["sale_id"], unique=True)
    op.create_index("ix_commission_entries_salesperson_id", "commission_entries", ["salesperson_id"])
    op.create_index("ix_commission_entries_payment_status", "commission_entries", ["payment_status"])
    op.create_index("ix_commission_entries_created_at", "commission_entries", ["created_at"])
    _enable_rls("commission_entries")


def downgrade() -> None:
    _disable_rls("commission_entries")
    op.drop_index("ix_commission_entries_created_at", table_name="commission_entries")
    op.drop_index("ix_commission_entries_payment_status", table_name="commission_entries")
    op.drop_index("ix_commission_entries_salesperson_id", table_name="commission_entries")
    op.drop_index("ix_commission_entries_sale_id", table_name="commission_entries")
    op.drop_index("ix_commission_entries_tenant_id", table_name="commission_entries")
    op.drop_table("commission_entries")
