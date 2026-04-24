"""Épico J1: cache de respostas FIPE (BrasilAPI) e referência FIPE no veículo.

Revision ID: 20250426_0009
Revises: 20250425_0008
Create Date: 2026-04-26

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision: str = "20250426_0009"
down_revision: Union[str, Sequence[str], None] = "20250425_0008"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "fipe_api_cache",
        sa.Column("cache_key", sa.String(512), primary_key=True),
        sa.Column("payload_json", JSONB, nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )
    op.create_index("ix_fipe_api_cache_expires_at", "fipe_api_cache", ["expires_at"])

    op.add_column("vehicles", sa.Column("fipe_codigo", sa.String(16), nullable=True))
    op.add_column(
        "vehicles",
        sa.Column("reference_fipe_price", sa.Numeric(14, 2), nullable=True),
    )
    op.add_column(
        "vehicles",
        sa.Column("fipe_reference_month", sa.String(80), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("vehicles", "fipe_reference_month")
    op.drop_column("vehicles", "reference_fipe_price")
    op.drop_column("vehicles", "fipe_codigo")

    op.drop_index("ix_fipe_api_cache_expires_at", table_name="fipe_api_cache")
    op.drop_table("fipe_api_cache")
