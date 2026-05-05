"""CNPJ em tenants, metadados de convite e superadmin em users.

Revision ID: 20260504_0018
Revises: 20260429_0017
Create Date: 2026-05-04

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "20260504_0018"
down_revision: Union[str, Sequence[str], None] = "20260429_0017"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("tenants", sa.Column("cnpj", sa.String(length=14), nullable=True))
    op.execute(
        sa.text(
            """
            WITH ranked AS (
                SELECT id, lpad((row_number() OVER (ORDER BY created_at))::text, 12, '0') AS seq
                FROM tenants
            )
            UPDATE tenants t
            SET cnpj = '99' || ranked.seq
            FROM ranked
            WHERE t.id = ranked.id
            """
        )
    )
    op.alter_column("tenants", "cnpj", nullable=False)
    op.create_index("ix_tenants_cnpj", "tenants", ["cnpj"], unique=True)

    op.add_column(
        "registration_invites",
        sa.Column("tenant_name", sa.String(length=255), nullable=False, server_default=""),
    )
    op.add_column(
        "registration_invites",
        sa.Column(
            "tenant_cnpj",
            sa.String(length=14),
            nullable=False,
            server_default="00000000000000",
        ),
    )
    op.create_index(
        "ix_registration_invites_tenant_cnpj",
        "registration_invites",
        ["tenant_cnpj"],
        unique=False,
    )
    op.alter_column("registration_invites", "tenant_name", server_default=None)
    op.alter_column("registration_invites", "tenant_cnpj", server_default=None)

    op.add_column(
        "users",
        sa.Column("is_superadmin", sa.Boolean(), nullable=False, server_default=sa.text("false")),
    )
    op.alter_column("users", "is_superadmin", server_default=None)


def downgrade() -> None:
    op.drop_column("users", "is_superadmin")

    op.drop_index("ix_registration_invites_tenant_cnpj", table_name="registration_invites")
    op.drop_column("registration_invites", "tenant_cnpj")
    op.drop_column("registration_invites", "tenant_name")

    op.drop_index("ix_tenants_cnpj", table_name="tenants")
    op.drop_column("tenants", "cnpj")
