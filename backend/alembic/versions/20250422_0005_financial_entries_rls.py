"""Lançamentos financeiros e RLS por tenant (Épico E).

Revision ID: 20250422_0005
Revises: 20250421_0004
Create Date: 2026-04-22

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "20250422_0005"
down_revision: Union[str, Sequence[str], None] = "20250421_0004"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "financial_entries",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", sa.Uuid(as_uuid=True), sa.ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False),
        sa.Column("data_competencia", sa.Date(), nullable=False),
        sa.Column("data_pagamento", sa.Date(), nullable=True),
        sa.Column("amount", sa.Numeric(14, 2), nullable=False),
        sa.Column("tipo", sa.String(16), nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("vehicle_id", sa.Uuid(as_uuid=True), sa.ForeignKey("vehicles.id", ondelete="SET NULL"), nullable=True),
        sa.Column("category", sa.String(120), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("ix_financial_entries_tenant_id", "financial_entries", ["tenant_id"])
    op.create_index("ix_financial_entries_data_competencia", "financial_entries", ["data_competencia"])
    op.create_index("ix_financial_entries_data_pagamento", "financial_entries", ["data_pagamento"])
    op.create_index("ix_financial_entries_vehicle_id", "financial_entries", ["vehicle_id"])

    op.execute(sa.text("ALTER TABLE financial_entries ENABLE ROW LEVEL SECURITY"))
    op.execute(
        sa.text(
            """
            CREATE POLICY tenant_isolation ON financial_entries
            FOR ALL
            USING (tenant_id = current_setting('app.current_tenant_id', true)::uuid)
            WITH CHECK (tenant_id = current_setting('app.current_tenant_id', true)::uuid)
            """
        )
    )


def downgrade() -> None:
    op.execute(sa.text("DROP POLICY IF EXISTS tenant_isolation ON financial_entries"))
    op.execute(sa.text("ALTER TABLE financial_entries DISABLE ROW LEVEL SECURITY"))

    op.drop_index("ix_financial_entries_vehicle_id", table_name="financial_entries")
    op.drop_index("ix_financial_entries_data_pagamento", table_name="financial_entries")
    op.drop_index("ix_financial_entries_data_competencia", table_name="financial_entries")
    op.drop_index("ix_financial_entries_tenant_id", table_name="financial_entries")
    op.drop_table("financial_entries")
