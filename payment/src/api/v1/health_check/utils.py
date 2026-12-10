import asyncio

from fastapi.requests import Request
from sqlalchemy import text


async def check_postgres(session) -> str:
    try:
        await asyncio.wait_for(session.execute(text("SELECT 1")), 3)
        return "ok"
    except Exception as e:
        return "unavailable"


async def check_kafka(request: Request) -> str:
    kafka = getattr(request.app.state, "kafka", None)
    if kafka is None:
        return "unavailable"
    try:
        await asyncio.wait_for(kafka.producer.client.fetch_all_metadata(), 3)
        return "ok"
    except Exception as e:
        return "unavailable"