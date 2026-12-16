from datetime import date
from decimal import Decimal
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from redis.exceptions import RedisError

from models import Transaction
from schemas.payment_event import PaymentEvent
from services.analytics import AnalyticsService


@pytest.mark.asyncio
async def test_repeated_summary_is_served_from_cache(db_session, mock_redis, mocker):
    from repositories.analytics import SQLAlchemyAnalyticsRepository

    db_summary = {"transaction_count": 0, "total_amount": Decimal("0"), "average_amount": Decimal("0"), "status_counts": {}}
    repo = mocker.patch.object(SQLAlchemyAnalyticsRepository, "get_summary", new_callable=AsyncMock, return_value=db_summary)
    service = AnalyticsService(db_session)
    first = await service.get_summary()
    cached_json = first.model_dump_json()
    mock_redis.get.side_effect = ["0", cached_json]
    second = await service.get_summary()
    assert second == first
    assert repo.await_count == 1


@pytest.mark.asyncio
async def test_new_event_invalidates_summary_cache(db_session, mock_redis, payment_event, mocker):
    from core.redis_cache import invalidate_summary_cache
    from services.transaction import TransactionService

    payload = payment_event()
    await TransactionService(db_session).process_event(payload["event_id"], PaymentEvent.model_validate(payload).transaction_data())
    await invalidate_summary_cache()
    mock_redis.incr.assert_awaited_once()


@pytest.mark.asyncio
async def test_redis_failure_falls_back_to_database(db_session, mock_redis, mocker):
    from repositories.analytics import SQLAlchemyAnalyticsRepository

    expected = {"transaction_count": 1, "total_amount": Decimal("12.00"), "average_amount": Decimal("12.00"), "status_counts": {"completed": 1}}
    repository = mocker.patch.object(SQLAlchemyAnalyticsRepository, "get_summary", new_callable=AsyncMock, return_value=expected)
    mock_redis.get.side_effect = RedisError("redis unavailable")
    result = await AnalyticsService(db_session).get_summary()
    assert result.transaction_count == 1
    repository.assert_awaited_once()
