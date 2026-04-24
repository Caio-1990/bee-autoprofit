"""Auditoria em lançamentos (G1) e rateio mensal (G2).

Revision ID: 20250424_0007
Revises: 20250423_0006
Create Date: 2026-04-24

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "20250424_0007"
down_revision: Union[str, Sequence[str], None] = "20250423_0006"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "financial_entries",
        sa.Column("created_by_user_id", sa.Uuid(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
    )
    op.add_column(
        "financial_entries",
        sa.Column("updated_by_user_id", sa.Uuid(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
    )
    op.create_index("ix_financial_entries_created_by_user_id", "financial_entries", ["created_by_user_id"])
    op.create_index("ix_financial_entries_updated_by_user_id", "financial_entries", ["updated_by_user_id"])

    op.create_table(
        "allocation_runs",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", sa.Uuid(as_uuid=True), sa.ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False),
        sa.Column("calendar_year", sa.Integer(), nullable=False),
        sa.Column("calendar_month", sa.Integer(), nullable=False),
        sa.Column("total_shop_costs", sa.Numeric(14, 2), nullable=False),
        sa.Column("total_eligible_vehicle_days", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("created_by_user_id", sa.Uuid(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.UniqueConstraint("tenant_id", "calendar_year", "calendar_month", name="uq_allocation_run_period"),
    )
    op.create_index("ix_allocation_runs_tenant_id", "allocation_runs", ["tenant_id"])

    op.create_table(
        "allocation_lines",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", sa.Uuid(as_uuid=True), sa.ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False),
        sa.Column("allocation_run_id", sa.Uuid(as_uuid=True), sa.ForeignKey("allocation_runs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("vehicle_id", sa.Uuid(as_uuid=True), sa.ForeignKey("vehicles.id", ondelete="CASCADE"), nullable=False),
        sa.Column("eligible_days", sa.Integer(), nullable=False),
        sa.Column("day_share", sa.Numeric(18, 10), nullable=False),
        sa.Column("allocated_amount", sa.Numeric(14, 2), nullable=False),
    )
    op.create_index("ix_allocation_lines_tenant_id", "allocation_lines", ["tenant_id"])
    op.create_index("ix_allocation_lines_allocation_run_id", "allocation_lines", ["allocation_run_id"])
    op.create_index("ix_allocation_lines_vehicle_id", "allocation_lines", ["vehicle_id"])

    for table in ("allocation_runs", "allocation_lines"):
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


def downgrade() -> None:
    for table in ("allocation_lines", "allocation_runs"):
        op.execute(sa.text(f"DROP POLICY IF EXISTS tenant_isolation ON {table}"))
        op.execute(sa.text(f"ALTER TABLE {table} DISABLE ROW LEVEL SECURITY"))

    op.drop_index("ix_allocation_lines_vehicle_id", table_name="allocation_lines")
    op.drop_index("ix_allocation_lines_allocation_run_id", table_name="allocation_lines")
    op.drop_index("ix_allocation_lines_tenant_id", table_name="allocation_lines")
    op.drop_table("allocation_lines")

    op.drop_index("ix_allocation_runs_tenant_id", table_name="allocation_runs")
    op.drop_table("allocation_runs")

    op.drop_index("ix_financial_entries_updated_by_user_id", table_name="financial_entries")
    op.drop_index("ix_financial_entries_created_by_user_id", table_name="financial_entries")
    op.drop_column("financial_entries", "updated_by_user_id")
    op.drop_column("financial_entries", "created_by_user_id")
