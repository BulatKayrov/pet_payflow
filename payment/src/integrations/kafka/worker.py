import asyncio
import datetime as dt
from decimal import Decimal
from uuid import UUID, uuid4

from pydantic import BaseModel, Field

from repositories.outbox import SQLAlchemyOutboxRepository
from services.payment_service import PaymentType


class SchemaSendMessage(BaseModel):
    event_type: str
    event_id: UUID = Field(default_factory=uuid4)
    payment_id: UUID
    amount: Decimal
    currency: str
    status: str
    timestamp: dt.datetime = Field(default_factory=lambda: dt.datetime.now(dt.timezone.utc))


class OutboxWorker:
    def __init__(self, session_factory, kafka):
        self.session_factory = session_factory
        self.kafka = kafka

    async def run(self):
        while True:
            try:
                await self.process_events()
                await asyncio.sleep(2)

            except asyncio.CancelledError:
                raise

            except Exception:
                await asyncio.sleep(5)

    async def process_events(self):
        async with self.session_factory() as session:
            async with session.begin():
                repo = SQLAlchemyOutboxRepository(session)

                events = await repo.get_unpublished()

                for event in events:
                    await self.kafka.send(
                        topic="payments",
                        message=SchemaSendMessage(
                            event_type=event.event_type,
                            event_id=event.uuid,
                            payment_id=event.payload["uuid"],
                            amount=event.payload["amount"],
                            currency=event.payload["currency"],
                            status=event.payload["status"],
                        ).model_dump(mode="json"),
                    )

                await repo.update_status(uuids=[event.uuid for event in events])

                await session.commit()
