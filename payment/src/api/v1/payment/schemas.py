from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, Field, ConfigDict

from core.database.models import StatusEnum


class CreatePayments(BaseModel):
    amount: Decimal = Field(
        gt=0,
        max_digits=12,
        decimal_places=2,
        example=["100.500"],
    )
    currency: str
    status: StatusEnum
    description: str
    idempotency_key: str


class ResponsePayments(CreatePayments):
    model_config = ConfigDict(from_attributes=True)
    uuid: UUID
