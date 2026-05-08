"""Veículos CRM Revendamais, settings, import_logs.

Revision ID: 20260508_0025
Revises: 20260507_0024
Create Date: 2026-05-08

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "20260508_0025"
down_revision: Union[str, Sequence[str], None] = "20260507_0024"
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
    op.alter_column(
        "vehicles",
        "notes",
        existing_type=sa.String(length=2000),
        type_=sa.Text(),
        existing_nullable=True,
    )
    op.add_column("vehicles", sa.Column("external_reference", sa.String(length=64), nullable=True))
    op.add_column("vehicles", sa.Column("imported_from", sa.String(length=32), nullable=True))
    op.add_column(
        "vehicles",
        sa.Column("last_import_sync", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column("vehicles", sa.Column("mileage_km", sa.Integer(), nullable=True))
    op.add_column("vehicles", sa.Column("color", sa.String(length=64), nullable=True))
    op.add_column("vehicles", sa.Column("fuel_type", sa.String(length=48), nullable=True))
    op.add_column("vehicles", sa.Column("transmission", sa.String(length=48), nullable=True))
    op.create_index("ix_vehicles_external_reference", "vehicles", ["external_reference"])
    op.create_index("ix_vehicles_imported_from", "vehicles", ["imported_from"])
    op.create_index(
        "uq_vehicles_tenant_external_reference",
        "vehicles",
        ["tenant_id", "external_reference"],
        unique=True,
        postgresql_where=sa.text("external_reference IS NOT NULL"),
    )

    op.create_table(
        "tenant_revendamais_settings",
        sa.Column("tenant_id", sa.Uuid(as_uuid=True), sa.ForeignKey("tenants.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("xml_url", sa.Text(), nullable=False, server_default=sa.text("''")),
        sa.Column("enabled", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("last_sync_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
    )

    op.create_table(
        "import_logs",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", sa.Uuid(as_uuid=True), sa.ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False),
        sa.Column("import_type", sa.String(length=32), nullable=False),
        sa.Column("triggered_by", sa.String(length=24), nullable=False),
        sa.Column(
            "triggered_by_user_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("vehicles_processed", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("vehicles_created", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("vehicles_updated", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("vehicles_skipped", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("xml_url", sa.Text(), nullable=True),
    )
    op.create_index("ix_import_logs_tenant_id", "import_logs", ["tenant_id"])
    op.create_index("ix_import_logs_status", "import_logs", ["status"])
    op.create_index("ix_import_logs_started_at", "import_logs", ["started_at"])
    _enable_rls("import_logs")


def downgrade() -> None:
    _disable_rls("import_logs")
    op.drop_index("ix_import_logs_started_at", table_name="import_logs")
    op.drop_index("ix_import_logs_status", table_name="import_logs")
    op.drop_index("ix_import_logs_tenant_id", table_name="import_logs")
    op.drop_table("import_logs")

    op.drop_table("tenant_revendamais_settings")

    op.drop_index("uq_vehicles_tenant_external_reference", table_name="vehicles")
    op.drop_index("ix_vehicles_imported_from", table_name="vehicles")
    op.drop_index("ix_vehicles_external_reference", table_name="vehicles")
    op.drop_column("vehicles", "transmission")
    op.drop_column("vehicles", "fuel_type")
    op.drop_column("vehicles", "color")
    op.drop_column("vehicles", "mileage_km")
    op.drop_column("vehicles", "last_import_sync")
    op.drop_column("vehicles", "imported_from")
    op.drop_column("vehicles", "external_reference")
    op.alter_column(
        "vehicles",
        "notes",
        existing_type=sa.Text(),
        type_=sa.String(length=2000),
        existing_nullable=True,
    )
