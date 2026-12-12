import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest


@pytest.mark.asyncio
async def test_consumer_invalidates_cache_after_new_event(payment_event, mocker):
    from consumer.payment_event_consumer import PaymentEventConsumer

    event = payment_event()
    message = SimpleNamespace(value=event, offset=1)
    consumer = PaymentEventConsumer()
    shutdown = asyncio.Event()
    consumer.consumer.getmany = AsyncMock()

    async def get_one_message(**kwargs):
        shutdown.set()
        return {0: [message]}

    consumer.consumer.getmany.side_effect = get_one_message
    consumer.consumer.commit = AsyncMock()
    session = AsyncMock()
    session_context = mocker.patch("consumer.payment_event_consumer.session")
    session_context.return_value.__aenter__ = AsyncMock(return_value=session)
    session_context.return_value.__aexit__ = AsyncMock(return_value=None)
    process = mocker.patch("consumer.payment_event_consumer.TransactionService.process_event", new_callable=AsyncMock, return_value=True)
    invalidate = mocker.patch("consumer.payment_event_consumer.invalidate_summary_cache", new_callable=AsyncMock)

    await consumer.run_loop(shutdown)

    process.assert_awaited_once()
    invalidate.assert_awaited_once()
    consumer.consumer.commit.assert_awaited_once()
