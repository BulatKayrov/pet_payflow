from decimal import Decimal

from pydantic import BaseModel


class AnalyticsSummary(BaseModel):
    transaction_count: int
    total_amount: Decimal
    average_amount: Decimal
    status_counts: dict[str, int]
