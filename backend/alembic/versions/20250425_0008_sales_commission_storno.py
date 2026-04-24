"""Vendas (H1), definições comissão/metas (H2), vínculos para estorno (H3).

Revision ID: 20250425_0008
Revises: 20250424_0007
Create Date: 2026-04-25

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "20250425_0008"
down_revision: Union[str, Sequence[str], None] = "20250424_0007"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "sales",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", sa.Uuid(as_uuid=True), sa.ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False),
        sa.Column("vehicle_id", sa.Uuid(as_uuid=True), sa.ForeignKey("vehicles.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("sale_competence_date", sa.Date(), nullable=False),
        sa.Column("total_amount", sa.Numeric(14, 2), nullable=False),
        sa.Column("seller_user_id", sa.Uuid(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_by_user_id", sa.Uuid(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.UniqueConstraint("vehicle_id", name="uq_sales_vehicle_id"),
    )
    op.create_index("ix_sales_tenant_id", "sales", ["tenant_id"])
    op.create_index("ix_sales_sale_competence_date", "sales", ["sale_competence_date"])

    op.create_table(
        "tenant_sales_settings",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", sa.Uuid(as_uuid=True), sa.ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False),
        sa.Column("commission_sale_percent", sa.Numeric(7, 4), nullable=True),
        sa.Column("commission_profit_percent", sa.Numeric(7, 4), nullable=True),
        sa.Column("goal_monthly_revenue", sa.Numeric(14, 2), nullable=True),
        sa.Column("goal_monthly_profit", sa.Numeric(14, 2), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.UniqueConstraint("tenant_id", name="uq_tenant_sales_settings_tenant"),
    )
    op.create_index("ix_tenant_sales_settings_tenant_id", "tenant_sales_settings", ["tenant_id"])

    op.add_column("financial_entries", sa.Column("sale_id", sa.Uuid(as_uuid=True), nullable=True))
    op.add_column("financial_entries", sa.Column("counterpart_entry_id", sa.Uuid(as_uuid=True), nullable=True))
    op.create_foreign_key(
        "fk_financial_entries_sale",
        "financial_entries",
        "sales",
        ["sale_id"],
        ["id"],
        ondelete="RESTRICT",
    )
    op.create_foreign_key(
        "fk_financial_entries_counterpart",
        "financial_entries",
        "financial_entries",
        ["counterpart_entry_id"],
        ["id"],
        ondelete="RESTRICT",
    )
    op.create_index("ix_financial_entries_sale_id", "financial_entries", ["sale_id"])
    op.create_index("ix_financial_entries_counterpart_entry_id", "financial_entries", ["counterpart_entry_id"])

    for table in ("sales", "tenant_sales_settings"):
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
    for table in ("tenant_sales_settings", "sales"):
        op.execute(sa.text(f"DROP POLICY IF EXISTS tenant_isolation ON {table}"))
        op.execute(sa.text(f"ALTER TABLE {table} DISABLE ROW LEVEL SECURITY"))

    op.drop_index("ix_financial_entries_counterpart_entry_id", table_name="financial_entries")
    op.drop_index("ix_financial_entries_sale_id", table_name="financial_entries")
    op.drop_constraint("fk_financial_entries_counterpart", "financial_entries", type_="foreignkey")
    op.drop_constraint("fk_financial_entries_sale", "financial_entries", type_="foreignkey")
    op.drop_column("financial_entries", "counterpart_entry_id")
    op.drop_column("financial_entries", "sale_id")

    op.drop_index("ix_tenant_sales_settings_tenant_id", table_name="tenant_sales_settings")
    op.drop_table("tenant_sales_settings")

    op.drop_index("ix_sales_sale_competence_date", table_name="sales")
    op.drop_index("ix_sales_tenant_id", table_name="sales")
    op.drop_table("sales")
