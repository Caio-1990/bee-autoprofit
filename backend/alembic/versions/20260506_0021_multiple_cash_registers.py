"""Multiplos caixas por conta bancaria.

Revision ID: 20260506_0021
Revises: 20260505_0020
Create Date: 2026-05-06

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "20260506_0021"
down_revision: Union[str, Sequence[str], None] = "20260505_0020"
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
        "bank_accounts",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", sa.Uuid(as_uuid=True), sa.ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False),
        sa.Column("bank_code", sa.String(length=8), nullable=True),
        sa.Column("bank_name", sa.String(length=120), nullable=False),
        sa.Column("branch", sa.String(length=32), nullable=True),
        sa.Column("account_number", sa.String(length=64), nullable=True),
        sa.Column("account_type", sa.String(length=24), nullable=False),
        sa.Column("nickname", sa.String(length=120), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
    )
    op.create_index("ix_bank_accounts_tenant_id", "bank_accounts", ["tenant_id"])
    op.create_index("ix_bank_accounts_is_active", "bank_accounts", ["is_active"])
    _enable_rls("bank_accounts")

    op.create_table(
        "cash_registers",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", sa.Uuid(as_uuid=True), sa.ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False),
        sa.Column(
            "bank_account_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("bank_accounts.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("opened_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("opened_by_user_id", sa.Uuid(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("opening_balance", sa.Numeric(14, 2), nullable=False),
        sa.Column("closed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("closed_by_user_id", sa.Uuid(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("closing_balance", sa.Numeric(14, 2), nullable=True),
        sa.Column("calculated_balance", sa.Numeric(14, 2), nullable=True),
        sa.Column("discrepancy", sa.Numeric(14, 2), nullable=True),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
    )
    op.create_index("ix_cash_registers_tenant_id", "cash_registers", ["tenant_id"])
    op.create_index("ix_cash_registers_bank_account_id", "cash_registers", ["bank_account_id"])
    op.create_index("ix_cash_registers_status", "cash_registers", ["status"])
    op.create_index("ix_cash_registers_opened_at", "cash_registers", ["opened_at"])
    _enable_rls("cash_registers")

    op.add_column(
        "financial_entries",
        sa.Column(
            "cash_register_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("cash_registers.id", ondelete="SET NULL"),
            nullable=True,
        ),
    )
    op.create_index("ix_financial_entries_cash_register_id", "financial_entries", ["cash_register_id"])


def downgrade() -> None:
    op.drop_index("ix_financial_entries_cash_register_id", table_name="financial_entries")
    op.drop_column("financial_entries", "cash_register_id")

    _disable_rls("cash_registers")
    op.drop_index("ix_cash_registers_opened_at", table_name="cash_registers")
    op.drop_index("ix_cash_registers_status", table_name="cash_registers")
    op.drop_index("ix_cash_registers_bank_account_id", table_name="cash_registers")
    op.drop_index("ix_cash_registers_tenant_id", table_name="cash_registers")
    op.drop_table("cash_registers")

    _disable_rls("bank_accounts")
    op.drop_index("ix_bank_accounts_is_active", table_name="bank_accounts")
    op.drop_index("ix_bank_accounts_tenant_id", table_name="bank_accounts")
    op.drop_table("bank_accounts")
