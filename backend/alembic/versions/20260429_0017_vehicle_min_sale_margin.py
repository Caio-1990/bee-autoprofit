"""Margem mínima de venda configurável por veículo.

Revision ID: 20260429_0017
Revises: 20260424_0016
Create Date: 2026-04-29

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "20260429_0017"
down_revision: Union[str, Sequence[str], None] = "20260424_0016"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "vehicles",
        sa.Column(
            "min_sale_margin_percent",
            sa.Numeric(5, 2),
            nullable=False,
            server_default=sa.text("5.00"),
        ),
    )


def downgrade() -> None:
    op.drop_column("vehicles", "min_sale_margin_percent")
