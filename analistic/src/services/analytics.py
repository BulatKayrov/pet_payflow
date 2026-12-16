from datetime import date
import hashlib
import json
import logging
from uuid import UUID

from pydantic import ValidationError
from core.config import settings
from core.redis_cache import SUMMARY_CACHE_VERSION_KEY, redis_client
from redis.exceptions import RedisError
from repositories.analytics import SQLAlchemyAnalyticsRepository
from schemas.analytics_summary import AnalyticsSummary

logger = logging.getLogger(__name__)


class AnalyticsService:
    def __init__(self, session):
        self.repository = SQLAlchemyAnalyticsRepository(session)

    async def get_summary(
        self,
        date_from: date | None = None,
        date_to: date | None = None,
        currency: str | None = None,
    ):
        cache_parameters = {
            "currency": currency.upper() if currency else None,
            "date_from": date_from.isoformat() if date_from else None,
            "date_to": date_to.isoformat() if date_to else None,
        }
        parameters_hash = hashlib.sha256(
            json.dumps(cache_parameters, sort_keys=True).encode("utf-8")
        ).hexdigest()
        cache_key = None
        cached_summary = None
        try:
            version = await redis_client.get(SUMMARY_CACHE_VERSION_KEY) or "0"
            cache_key = f"analytics:summary:event-time:v{version}:{parameters_hash}"
            cached_summary = await redis_client.get(cache_key)
        except RedisError:
            cache_key = None
            logger.warning("Redis недоступен: загружаю сводку аналитики из БД", exc_info=True)

        if cached_summary is not None:
            try:
                validated_cached_summary = AnalyticsSummary.model_validate_json(cached_summary)
                logger.info("Сводка аналитики загружена из кеша (%s)", cache_key)
                return validated_cached_summary
            except ValidationError:
                logger.warning("Некорректная запись кеша: загружаю сводку из БД", exc_info=True)

        logger.info("Сводки нет в кеше: запрашиваю данные из БД")
        summary = await self.repository.get_summary(date_from, date_to, currency)
        validated_summary = AnalyticsSummary.model_validate(summary)
        if cache_key is not None:
            try:
                await redis_client.setex(
                    cache_key,
                    settings.SUMMARY_CACHE_TTL_SECONDS,
                    validated_summary.model_dump_json(),
                )
            except RedisError:
                logger.warning("Не удалось сохранить сводку в Redis", exc_info=True)
        return validated_summary

    async def list_transactions(
        self,
        limit: int = 50,
        offset: int = 0,
        status: str | None = None,
        currency: str | None = None,
        date_from: date | None = None,
        date_to: date | None = None,
    ):
        return await self.repository.list_transactions(
            limit, offset, status, currency, date_from, date_to
        )

    async def get_transaction(self, payment_id: UUID):
        return await self.repository.get_transaction(payment_id)
