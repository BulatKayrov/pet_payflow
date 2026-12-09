from sqlalchemy import select, update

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

    async def get_unpublished(self):
        stmt = (
            select(OutboxEvents)
            .where(OutboxEvents.published == False)
            .limit(10)
            .with_for_update(skip_locked=True)
        )
        res = await self.session.execute(stmt)
        return res.scalars().all()

    async def update_status(self, uuids: list[str]):
        stmt = (
            update(OutboxEvents)
            .where(OutboxEvents.uuid.in_(uuids))
            .values(published=True)
        )
        await self.session.execute(stmt)
