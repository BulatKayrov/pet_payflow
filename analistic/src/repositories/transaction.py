from sqlalchemy import select

from models import Transaction


class SQLAlchemyTransactionRepository:
    def __init__(self, session):
        self.session = session

    async def create(self, data):
        obj = Transaction(**data)
        self.session.add(obj)
        await self.session.flush()
        return obj

    async def upsert(self, data):
        result = await self.session.execute(
            select(Transaction).where(Transaction.payment_id == data["payment_id"])
        )
        obj = result.scalar_one_or_none()
        if obj is None:
            return await self.create(data)
        for key, value in data.items():
            setattr(obj, key, value)
        await self.session.flush()
        return obj
