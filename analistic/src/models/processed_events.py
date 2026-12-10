from uuid import UUID, uuid4
from sqlalchemy.orm import Mapped, mapped_column
from .base import Base
from .datetime_mixin import DateTimeMixin


class ProcessedEvents(DateTimeMixin, Base):
    __tablename__ = "processed_events"

    event_id: Mapped[UUID] = mapped_column(
        primary_key=True,
        default=uuid4,
        unique=True,
        index=True,
    )
