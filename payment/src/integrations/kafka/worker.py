import asyncio
import datetime as dt
import json
from decimal import Decimal
from uuid import UUID, uuid4

import structlog
from pydantic import BaseModel, Field

from repositories.outbox import SQLAlchemyOutboxRepository
from services.payment_service import PaymentType

logger = structlog.get_logger(__name__)


class SchemaSendMessage(BaseModel):
    event_type: str
    event_id: UUID = Field(default_factory=uuid4)
    payment_id: UUID
    amount: Decimal
    currency: str
    status: str
    timestamp: dt.datetime = Field(
        default_factory=lambda: dt.datetime.now(dt.timezone.utc)
    )


class OutboxWorker:
    def __init__(self, session_factory, kafka):
        self.session_factory = session_factory
        self.kafka = kafka

    async def run(self):
        logger.info("outbox_worker.started")
        while True:
            try:
                await self.process_events()
                await asyncio.sleep(2)

            except asyncio.CancelledError:
                logger.info("outbox_worker.stopped")
                raise

            except Exception:
                logger.exception("outbox_worker.iteration_failed", retry_in_sec=5)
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
                    logger.debug(
                        "outbox_worker.event_sent",
                        event_id=str(event.uuid),
                        event_type=event.event_type,
                        payment_id=event.payload["uuid"],
                    )

                await repo.update_status(uuids=[event.uuid for event in events])
                if events:
                    logger.info("outbox_worker.batch_published", count=len(events))

                await session.commit()
