from typing import Any

from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base
from .mixins.datetime_mixins import DateTimeMixin


class OutboxEvents(DateTimeMixin, Base):
    """event_type (str), payload (JSONB), created_at, published (bool, default false)"""

    __tablename__ = "outbox_events"
    event_type: Mapped[str]
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)
    published: Mapped[bool] = mapped_column(default=False)
