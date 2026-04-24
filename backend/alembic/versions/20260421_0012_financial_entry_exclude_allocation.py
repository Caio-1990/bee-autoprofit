"""Flag para excluir despesa da loja do rateio mensal.

Revision ID: 20260421_0012
Revises: 20250428_0011
Create Date: 2026-04-21

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "20260421_0012"
down_revision: Union[str, Sequence[str], None] = "20250428_0011"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "financial_entries",
        sa.Column(
            "exclude_from_shop_allocation",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
    )


def downgrade() -> None:
    op.drop_column("financial_entries", "exclude_from_shop_allocation")
