import asyncio
import json
import logging

from aiokafka import AIOKafkaConsumer
from core.config import settings
from core.database_helper import session
from core.redis_cache import invalidate_summary_cache
from schemas.payment_event import PaymentEvent
from services.transaction import TransactionService

logger = logging.getLogger(__name__)


class PaymentEventConsumer:
    def __init__(self):
        self.consumer = AIOKafkaConsumer(
            "payments",  # топик
            bootstrap_servers=settings.BOOTSTRAP_SERVERS,
            group_id=settings.GROUP_ID,  # группа консьюмеров
            auto_offset_reset="earliest",  # с чего начинать, если офсета нет
            enable_auto_commit=False,  # автокоммит офсетов
            value_deserializer=lambda v: json.loads(v.decode("utf-8")),
        )

    async def start(self):
        await self.consumer.start()

    async def is_healthy(self) -> bool:
        await self.consumer.topics()
        return True

    async def run_loop(self, shutdown_event: asyncio.Event) -> None:
        try:
            while not shutdown_event.is_set():
                messages = await self.consumer.getmany(timeout_ms=500, max_records=1)
                for partition_messages in messages.values():
                    for msg in partition_messages:
                        try:
                            msg_schema = PaymentEvent.model_validate(msg.value)
                            async with session() as async_session:
                                service = TransactionService(async_session)
                                processed = await service.process_event(
                                    event_id=msg_schema.event_id,
                                    transaction_data=msg_schema.model_dump(
                                        include={
                                            "payment_id",
                                            "amount",
                                            "event_type",
                                            "status",
                                            "currency",
                                        }
                                    ),
                                )
                            if not processed:
                                logger.warning("Повторное событие %s пропущено", msg_schema.event_id)
                            else:
                                await invalidate_summary_cache()
                            await self.consumer.commit()
                        except Exception:
                            logger.exception("Ошибка обработки события Kafka со смещением %s", msg.offset)
                            continue

                        if shutdown_event.is_set():
                            return
        except asyncio.CancelledError:
            raise
        except Exception:
            logger.exception("Ошибка в цикле обработки Kafka-событий")

    async def stop(self):
        await self.consumer.stop()
