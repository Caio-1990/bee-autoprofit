"""Categorias de custo CMV por tenant e FK em financial_entries (Épico F).

Revision ID: 20250423_0006
Revises: 20250422_0005
Create Date: 2026-04-23

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "20250423_0006"
down_revision: Union[str, Sequence[str], None] = "20250422_0005"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "vehicle_cost_categories",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", sa.Uuid(as_uuid=True), sa.ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False),
        sa.Column("slug", sa.String(64), nullable=False),
        sa.Column("name", sa.String(160), nullable=False),
        sa.Column("sort_order", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.UniqueConstraint("tenant_id", "slug", name="uq_vehicle_cost_category_tenant_slug"),
    )
    op.create_index("ix_vehicle_cost_categories_tenant_id", "vehicle_cost_categories", ["tenant_id"])

    op.execute(sa.text("ALTER TABLE vehicle_cost_categories ENABLE ROW LEVEL SECURITY"))
    op.execute(
        sa.text(
            """
            CREATE POLICY tenant_isolation ON vehicle_cost_categories
            FOR ALL
            USING (tenant_id = current_setting('app.current_tenant_id', true)::uuid)
            WITH CHECK (tenant_id = current_setting('app.current_tenant_id', true)::uuid)
            """
        )
    )

    op.execute(
        sa.text(
            """
            INSERT INTO vehicle_cost_categories (id, tenant_id, slug, name, sort_order, is_active, created_at)
            SELECT gen_random_uuid(), t.id, v.slug, v.name, v.sort_order, true, now()
            FROM tenants t
            CROSS JOIN (
                VALUES
                    ('compra', 'Compra / aquisição', 10),
                    ('pecas', 'Peças e reparação', 20),
                    ('documentacao', 'Documentação e taxas', 30),
                    ('transporte', 'Transporte e logística', 40),
                    ('outros', 'Outros custos diretos', 90)
            ) AS v(slug, name, sort_order)
            """
        )
    )

    op.add_column(
        "financial_entries",
        sa.Column("vehicle_cost_category_id", sa.Uuid(as_uuid=True), nullable=True),
    )
    op.create_foreign_key(
        "fk_financial_entries_vehicle_cost_category",
        "financial_entries",
        "vehicle_cost_categories",
        ["vehicle_cost_category_id"],
        ["id"],
        ondelete="RESTRICT",
    )
    op.create_index("ix_financial_entries_vehicle_cost_category_id", "financial_entries", ["vehicle_cost_category_id"])


def downgrade() -> None:
    op.drop_index("ix_financial_entries_vehicle_cost_category_id", table_name="financial_entries")
    op.drop_constraint("fk_financial_entries_vehicle_cost_category", "financial_entries", type_="foreignkey")
    op.drop_column("financial_entries", "vehicle_cost_category_id")

    op.execute(sa.text("DROP POLICY IF EXISTS tenant_isolation ON vehicle_cost_categories"))
    op.execute(sa.text("ALTER TABLE vehicle_cost_categories DISABLE ROW LEVEL SECURITY"))

    op.drop_index("ix_vehicle_cost_categories_tenant_id", table_name="vehicle_cost_categories")
    op.drop_table("vehicle_cost_categories")
