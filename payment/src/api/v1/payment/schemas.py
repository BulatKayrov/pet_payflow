from decimal import Decimal
from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel, Field, ConfigDict

from core.database.models import StatusEnum


class Currency(StrEnum):
    RUB = "RUB"
    USD = "USD"
    EUR = "EUR"


class CreatePayments(BaseModel):
    model_config = ConfigDict(extra="forbid")

    amount: Decimal = Field(
        gt=0,
        max_digits=12,
        decimal_places=2,
        examples=["100.50"],
    )
    currency: Currency
    description: str
    idempotency_key: str


class ResponsePayments(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    uuid: UUID
    amount: Decimal
    currency: str
    status: StatusEnum
    description: str
    idempotency_key: str
