import logging

from redis.asyncio import Redis
from redis.exceptions import RedisError

from core.config import settings

logger = logging.getLogger(__name__)

redis_client = Redis.from_url(
    settings.REDIS_URL,
    decode_responses=True,
    socket_connect_timeout=1,
    socket_timeout=1,
)

SUMMARY_CACHE_VERSION_KEY = "analytics:summary:version"


async def close_redis() -> None:
    try:
        await redis_client.aclose()
    except RedisError:
        logger.warning("Не удалось закрыть соединение с Redis", exc_info=True)


async def invalidate_summary_cache() -> None:
    try:
        await redis_client.incr(SUMMARY_CACHE_VERSION_KEY)
        logger.info("Кеш сводки аналитики сброшен")
    except RedisError:
        logger.warning("Redis недоступен: кеш сводки не сброшен", exc_info=True)
