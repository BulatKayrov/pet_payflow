from datetime import date, datetime, time, timedelta
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from models import Transaction


class SQLAlchemyAnalyticsRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    @staticmethod
    def _filters(date_from: date | None, date_to: date | None, currency: str | None):
        filters = []
        if date_from is not None:
            filters.append(Transaction.created_at >= datetime.combine(date_from, time.min))
        if date_to is not None:
            filters.append(
                Transaction.created_at < datetime.combine(date_to + timedelta(days=1), time.min)
            )
        if currency is not None:
            filters.append(func.upper(Transaction.currency) == currency.upper())
        return filters

    async def get_summary(self, date_from: date | None, date_to: date | None, currency: str | None):
        filters = self._filters(date_from, date_to, currency)
        totals_result = await self.session.execute(
            select(
                func.count(Transaction.payment_id),
                func.coalesce(func.sum(Transaction.amount), 0),
                func.coalesce(func.avg(Transaction.amount), 0),
            ).where(*filters)
        )
        transaction_count, total_amount, average_amount = totals_result.one()

        status_result = await self.session.execute(
            select(Transaction.status, func.count(Transaction.payment_id))
            .where(*filters)
            .group_by(Transaction.status)
        )
        return {
            "transaction_count": transaction_count,
            "total_amount": total_amount,
            "average_amount": average_amount,
            "status_counts": {status.lower(): count for status, count in status_result.all()},
        }

    async def list_transactions(
        self,
        limit: int,
        offset: int,
        status: str | None,
        currency: str | None,
        date_from: date | None,
        date_to: date | None,
    ) -> list[Transaction]:
        filters = self._filters(date_from, date_to, currency)
        if status is not None:
            filters.append(func.upper(Transaction.status) == status.upper())
        result = await self.session.execute(
            select(Transaction)
            .where(*filters)
            .order_by(Transaction.created_at.desc(), Transaction.payment_id)
            .limit(limit)
            .offset(offset)
        )
        return list(result.scalars().all())

    async def get_transaction(self, payment_id: UUID) -> Transaction | None:
        result = await self.session.execute(
            select(Transaction).where(Transaction.payment_id == payment_id)
        )
        return result.scalar_one_or_none()
