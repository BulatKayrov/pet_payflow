from sqlalchemy import func, select

import pytest

from models import ProcessedEvents, Transaction
from services.transaction import TransactionService


@pytest.mark.asyncio
async def test_new_event_is_persisted(db_session, payment_event):
    payload = payment_event()
    service = TransactionService(db_session)
    processed = await service.process_event(
        payload["event_id"],
        {key: payload[key] for key in ("payment_id", "amount", "event_type", "status", "currency")},
    )
    assert processed is True
    assert await db_session.scalar(select(func.count()).select_from(Transaction)) == 1
    assert await db_session.scalar(select(func.count()).select_from(ProcessedEvents)) == 1


@pytest.mark.asyncio
async def test_duplicate_event_is_ignored(db_session, payment_event):
    payload = payment_event()
    service = TransactionService(db_session)
    fields = {key: payload[key] for key in ("payment_id", "amount", "event_type", "status", "currency")}
    assert await service.process_event(payload["event_id"], fields) is True
    assert await service.process_event(payload["event_id"], fields) is False
    assert await db_session.scalar(select(func.count()).select_from(Transaction)) == 1
    assert await db_session.scalar(select(func.count()).select_from(ProcessedEvents)) == 1
