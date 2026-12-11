"""add transaction status and currency

Revision ID: 2026_12_12_0001
Revises: 6d6c89e08aef
Create Date: 2026-12-12

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "2026_12_12_0001"
down_revision: Union[str, Sequence[str], None] = "6d6c89e08aef"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "transactions",
        sa.Column("status", sa.String(length=32), nullable=False, server_default="unknown"),
    )
    op.add_column(
        "transactions",
        sa.Column("currency", sa.String(length=3), nullable=False, server_default="XXX"),
    )
    op.create_index("ix_transactions_status", "transactions", ["status"])
    op.create_index("ix_transactions_currency", "transactions", ["currency"])
    op.alter_column("transactions", "status", server_default=None)
    op.alter_column("transactions", "currency", server_default=None)


def downgrade() -> None:
    op.drop_index("ix_transactions_currency", table_name="transactions")
    op.drop_index("ix_transactions_status", table_name="transactions")
    op.drop_column("transactions", "currency")
    op.drop_column("transactions", "status")
