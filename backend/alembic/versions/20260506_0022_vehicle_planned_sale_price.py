"""Valor de venda planejado no veiculo (Epico P).

Revision ID: 20260506_0022
Revises: 20260506_0021
Create Date: 2026-05-06

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "20260506_0022"
down_revision: Union[str, Sequence[str], None] = "20260506_0021"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "vehicles",
        sa.Column("planned_sale_price", sa.Numeric(10, 2), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("vehicles", "planned_sale_price")
