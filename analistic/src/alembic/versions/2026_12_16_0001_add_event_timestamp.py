"""Persist the original payment event time for analytics."""

from alembic import op
import sqlalchemy as sa


revision = "2026_12_16_0001"
down_revision = "2026_12_12_0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "transactions",
        sa.Column("event_timestamp", sa.DateTime(timezone=True), nullable=True),
    )
    # Старые записи не содержат времени события. Сохраняем их прежнюю дату отчёта.
    op.execute("UPDATE transactions SET event_timestamp = created_at AT TIME ZONE 'UTC'")
    op.alter_column("transactions", "event_timestamp", nullable=False)
    op.create_index("ix_transactions_event_timestamp", "transactions", ["event_timestamp"])


def downgrade() -> None:
    op.drop_index("ix_transactions_event_timestamp", table_name="transactions")
    op.drop_column("transactions", "event_timestamp")
