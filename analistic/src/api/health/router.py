import asyncio

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from redis.exceptions import RedisError
from sqlalchemy import text

from core.database_helper import engine
from core.redis_cache import redis_client

router = APIRouter()


@router.get(path="/ping", status_code=200)
async def ping():
    return {"status": 200}


@router.get(path="/live", status_code=200)
async def live():
    return {"status": "ok"}


@router.get(path="/ready")
async def ready(request: Request):
    async def check_postgres():
        try:
            async with engine.connect() as connection:
                await connection.execute(text("SELECT 1"))
            return "ok"
        except Exception:
            return "unavailable"

    async def check_kafka():
        try:
            if request.app.state.consumer_task.done():
                return "unavailable"
            consumer = request.app.state.payment_consumer
            await consumer.is_healthy()
            return "ok"
        except Exception:
            return "unavailable"

    async def check_redis():
        try:
            await redis_client.ping()
            return "ok"
        except RedisError:
            return "unavailable"

    postgres, kafka, redis = await asyncio.gather(
        check_postgres(), check_kafka(), check_redis()
    )
    checks = {"postgres": postgres, "kafka": kafka, "redis": redis}
    status_code = 200 if all(value == "ok" for value in checks.values()) else 503
    return JSONResponse(status_code=status_code, content=checks)
