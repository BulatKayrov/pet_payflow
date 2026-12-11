from datetime import date
from uuid import UUID

from repositories.analytics import SQLAlchemyAnalyticsRepository


class AnalyticsService:
    def __init__(self, session):
        self.repository = SQLAlchemyAnalyticsRepository(session)

    async def get_summary(
        self,
        date_from: date | None = None,
        date_to: date | None = None,
        currency: str | None = None,
    ):
        return await self.repository.get_summary(date_from, date_to, currency)

    async def list_transactions(
        self,
        limit: int = 50,
        offset: int = 0,
        status: str | None = None,
        currency: str | None = None,
        date_from: date | None = None,
        date_to: date | None = None,
    ):
        return await self.repository.list_transactions(
            limit, offset, status, currency, date_from, date_to
        )

    async def get_transaction(self, payment_id: UUID):
        return await self.repository.get_transaction(payment_id)
