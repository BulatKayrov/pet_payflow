from datetime import datetime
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
