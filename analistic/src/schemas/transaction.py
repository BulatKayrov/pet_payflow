from decimal import Decimal
from uuid import UUID
from datetime import datetime


from pydantic import BaseModel, ConfigDict


class TransactionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    payment_id: UUID
    amount: Decimal
    event_type: str
    status: str
    currency: str
    event_timestamp: datetime
    created_at: datetime
    updated_at: datetime
    processed_at: datetime
