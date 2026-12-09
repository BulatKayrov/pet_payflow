from sqlalchemy import select

from core.database.models import OutboxEvents


class SQLAlchemyOutboxRepository:
    def __init__(self, session):
        self.session = session

    async def create(self, event_type, payload):
        record = OutboxEvents(event_type=event_type, payload=payload)
        self.session.add(record)
        await self.session.flush()
        return record

    async def get_all(self):
        res = (await self.session.execute(select(OutboxEvents))).scalars().all()
        return res
