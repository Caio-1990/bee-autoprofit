"""Funcionarios e config de vendedor; venda com employee_id.

Revision ID: 20260506_0023
Revises: 20260506_0022
Create Date: 2026-05-06

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "20260506_0023"
down_revision: Union[str, Sequence[str], None] = "20260506_0022"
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
        "employees",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", sa.Uuid(as_uuid=True), sa.ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False),
        sa.Column("user_id", sa.Uuid(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("full_name", sa.String(length=200), nullable=False),
        sa.Column("cpf", sa.String(length=11), nullable=False),
        sa.Column("email", sa.String(length=254), nullable=True),
        sa.Column("phone", sa.String(length=32), nullable=True),
        sa.Column("employee_type", sa.String(length=24), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("hire_date", sa.Date(), nullable=True),
        sa.Column("termination_date", sa.Date(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
    )
    op.create_index("ix_employees_tenant_id", "employees", ["tenant_id"])
    op.create_index("ix_employees_user_id", "employees", ["user_id"])
    op.create_index("ix_employees_is_active", "employees", ["is_active"])
    op.create_index("ix_employees_employee_type", "employees", ["employee_type"])
    op.create_index("ix_employees_cpf", "employees", ["cpf"])
    op.create_index(
        "uq_employees_tenant_user_id",
        "employees",
        ["tenant_id", "user_id"],
        unique=True,
        postgresql_where=sa.text("user_id IS NOT NULL"),
    )
    op.create_unique_constraint("uq_employees_tenant_cpf", "employees", ["tenant_id", "cpf"])
    _enable_rls("employees")

    op.create_table(
        "salesperson_config",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", sa.Uuid(as_uuid=True), sa.ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False),
        sa.Column(
            "employee_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("employees.id", ondelete="CASCADE"),
            nullable=False,
            unique=True,
        ),
        sa.Column("commission_type", sa.String(length=24), nullable=False),
        sa.Column("commission_rate", sa.Numeric(precision=6, scale=2), nullable=True),
        sa.Column("commission_fixed_value", sa.Numeric(precision=14, scale=2), nullable=True),
        sa.Column("monthly_sales_target", sa.Numeric(precision=14, scale=2), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
    )
    op.create_index("ix_salesperson_config_tenant_id", "salesperson_config", ["tenant_id"])
    op.create_index("ix_salesperson_config_employee_id", "salesperson_config", ["employee_id"])
    _enable_rls("salesperson_config")

    op.add_column(
        "sales",
        sa.Column(
            "employee_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("employees.id", ondelete="SET NULL"),
            nullable=True,
        ),
    )
    op.create_index("ix_sales_employee_id", "sales", ["employee_id"])


def downgrade() -> None:
    op.drop_index("ix_sales_employee_id", table_name="sales")
    op.drop_column("sales", "employee_id")

    _disable_rls("salesperson_config")
    op.drop_index("ix_salesperson_config_employee_id", table_name="salesperson_config")
    op.drop_index("ix_salesperson_config_tenant_id", table_name="salesperson_config")
    op.drop_table("salesperson_config")

    _disable_rls("employees")
    op.drop_constraint("uq_employees_tenant_cpf", "employees", type_="unique")
    op.drop_index("uq_employees_tenant_user_id", table_name="employees")
    op.drop_index("ix_employees_cpf", table_name="employees")
    op.drop_index("ix_employees_employee_type", table_name="employees")
    op.drop_index("ix_employees_is_active", table_name="employees")
    op.drop_index("ix_employees_user_id", table_name="employees")
    op.drop_index("ix_employees_tenant_id", table_name="employees")
    op.drop_table("employees")
