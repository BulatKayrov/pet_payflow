"""
amount (Decimal) – сумма. Почему не float? Разберись.
currency (str) – валюта (RUB, USD, EUR)
status (Enum) – статус платежа
description, created_at, updated_at
idempotency_key (unique) – ключ для защиты от дублирования платежей

"""

from decimal import Decimal
from enum import StrEnum

from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import Enum, Numeric

from .base import Base
from .mixins.datetime_mixins import DateTimeMixin


class StatusEnum(StrEnum):
    """PENDING → PROCESSING → COMPLETED / FAILED"""

    PENDING = "PENDING"
    PROCESSING = "PROCESSING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class Payments(DateTimeMixin, Base):
    __tablename__ = "payments"

    amount: Mapped[Decimal] = mapped_column(Numeric(precision=12, scale=2))
    currency: Mapped[str]
    status: Mapped[StatusEnum] = mapped_column(
        Enum(StatusEnum, name="payment_status", create_type=False),
        default=StatusEnum.PENDING,
    )
    description: Mapped[str]
    idempotency_key: Mapped[str] = mapped_column(unique=True)

    def __str__(self):
        return self.__class__.__name__

    def __repr__(self) -> str:
        return self.__str__()
