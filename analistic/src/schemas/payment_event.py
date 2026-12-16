from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class PaymentEvent(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    event_type: str
    event_id: UUID
    payment_id: UUID
    amount: Decimal
    currency: str
    status: str
    timestamp: datetime

    def transaction_data(self) -> dict:
        timestamp = self.timestamp
        if timestamp.tzinfo is None:
            timestamp = timestamp.replace(tzinfo=UTC)
        return {
            "payment_id": self.payment_id,
            "amount": self.amount,
            "event_type": self.event_type,
            "status": self.status,
            "currency": self.currency,
            "event_timestamp": timestamp.astimezone(UTC),
        }
