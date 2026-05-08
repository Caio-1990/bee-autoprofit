"""Tenant CRM integration toggle.

Revision ID: 20260506_0026
Revises: 20260508_0025
Create Date: 2026-05-06
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "20260506_0026"
down_revision: Union[str, Sequence[str], None] = "20260508_0025"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "tenants",
        sa.Column(
            "crm_integration_enabled",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
    )
    op.add_column(
        "registration_invites",
        sa.Column(
            "crm_integration_enabled",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
    )


def downgrade() -> None:
    op.drop_column("registration_invites", "crm_integration_enabled")
    op.drop_column("tenants", "crm_integration_enabled")
