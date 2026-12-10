import asyncio

import structlog
from fastapi.requests import Request
from sqlalchemy import text

logger = structlog.get_logger(__name__)


async def check_postgres(session) -> str:
    try:
        await asyncio.wait_for(session.execute(text("SELECT 1")), 3)
        return "ok"
    except Exception as e:
        logger.warning("healthcheck.postgres_unavailable", error=e.__class__.__name__)
        return "unavailable"


async def check_kafka(request: Request) -> str:
    kafka = getattr(request.app.state, "kafka", None)
    if kafka is None:
        logger.warning("healthcheck.kafka_unavailable", error="producer_not_initialized")
        return "unavailable"
    try:
        await asyncio.wait_for(kafka.producer.client.fetch_all_metadata(), 3)
        return "ok"
    except Exception as e:
        logger.warning("healthcheck.kafka_unavailable", error=e.__class__.__name__)
        return "unavailable"