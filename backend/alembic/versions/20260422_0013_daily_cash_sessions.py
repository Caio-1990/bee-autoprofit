"""Sessões de caixa por dia civil (abertura / fecho).

Revision ID: 20260422_0013
Revises: 20260421_0012
Create Date: 2026-04-22

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "20260422_0013"
down_revision: Union[str, Sequence[str], None] = "20260421_0012"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "daily_cash_sessions",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column(
            "tenant_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("tenants.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("business_date", sa.Date(), nullable=False),
        sa.Column("opening_balance", sa.Numeric(14, 2), nullable=False, server_default="0"),
        sa.Column("closing_balance", sa.Numeric(14, 2), nullable=True),
        sa.Column("status", sa.String(16), nullable=False, server_default="aberto"),
        sa.Column("notes_open", sa.Text(), nullable=True),
        sa.Column("notes_close", sa.Text(), nullable=True),
        sa.Column("opened_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("opened_by_user_id", sa.Uuid(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("closed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("closed_by_user_id", sa.Uuid(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.UniqueConstraint("tenant_id", "business_date", name="uq_daily_cash_sessions_tenant_date"),
    )
    op.create_index("ix_daily_cash_sessions_tenant_id", "daily_cash_sessions", ["tenant_id"])
    op.create_index("ix_daily_cash_sessions_business_date", "daily_cash_sessions", ["business_date"])

    op.execute(sa.text("ALTER TABLE daily_cash_sessions ENABLE ROW LEVEL SECURITY"))
    op.execute(
        sa.text(
            """
            CREATE POLICY tenant_isolation ON daily_cash_sessions
            FOR ALL
            USING (tenant_id = current_setting('app.current_tenant_id', true)::uuid)
            WITH CHECK (tenant_id = current_setting('app.current_tenant_id', true)::uuid)
            """
        )
    )


def downgrade() -> None:
    op.execute(sa.text("DROP POLICY IF EXISTS tenant_isolation ON daily_cash_sessions"))
    op.execute(sa.text("ALTER TABLE daily_cash_sessions DISABLE ROW LEVEL SECURITY"))
    op.drop_index("ix_daily_cash_sessions_business_date", table_name="daily_cash_sessions")
    op.drop_index("ix_daily_cash_sessions_tenant_id", table_name="daily_cash_sessions")
    op.drop_table("daily_cash_sessions")
