from sqlalchemy import select

from models import ProcessedEvents


class SQLAlchemyProcessedEventsRepository:
    def __init__(self, session):
        self.session = session

    async def exists(self, event_id) -> bool:
        result = await self.session.execute(
            select(ProcessedEvents.event_id).where(ProcessedEvents.event_id == event_id)
        )
        return result.scalar_one_or_none() is not None

    async def create(self, event_id):
        processed_event = ProcessedEvents(event_id=event_id)
        self.session.add(processed_event)
        await self.session.flush()
        return processed_event
