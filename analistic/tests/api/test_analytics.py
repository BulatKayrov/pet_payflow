from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

import pytest

BASE = "/api/v1/analytics"


@pytest.mark.asyncio
async def test_summary_aggregates(client, session_factory, mocker):
    from models import Transaction

    async with session_factory() as session:
        session.add_all([
            Transaction(payment_id=uuid4(), amount=Decimal("10.00"), status="COMPLETED", currency="RUB", event_type="payment.completed", event_timestamp=datetime.now(UTC)),
            Transaction(payment_id=uuid4(), amount=Decimal("30.00"), status="FAILED", currency="RUB", event_type="payment.failed", event_timestamp=datetime.now(UTC)),
        ])
        await session.commit()
    response = await client.get(f"{BASE}/summary")
    assert response.status_code == 200
    summary = response.json()
    assert summary["transaction_count"] == 2
    assert Decimal(summary["total_amount"]) == Decimal("40.00")
    assert Decimal(summary["average_amount"]) == Decimal("20.00")
    assert summary["status_counts"] == {"completed": 1, "failed": 1}


@pytest.mark.asyncio
async def test_transaction_list_pagination_and_filters(client, session_factory):
    from models import Transaction

    ids = [uuid4() for _ in range(3)]
    async with session_factory() as session:
        session.add_all([
            Transaction(payment_id=ids[0], amount=Decimal("10.00"), status="COMPLETED", currency="RUB", event_type="payment.completed", event_timestamp=datetime.now(UTC)),
            Transaction(payment_id=ids[1], amount=Decimal("20.00"), status="FAILED", currency="RUB", event_type="payment.failed", event_timestamp=datetime.now(UTC)),
            Transaction(payment_id=ids[2], amount=Decimal("30.00"), status="COMPLETED", currency="USD", event_type="payment.completed", event_timestamp=datetime.now(UTC)),
        ])
        await session.commit()
    page = await client.get(f"{BASE}/transactions", params={"limit": 1, "offset": 1})
    assert page.status_code == 200 and len(page.json()) == 1
    selected = await client.get(f"{BASE}/transactions", params={"status": "completed", "currency": "RUB"})
    assert selected.status_code == 200
    assert len(selected.json()) == 1
    assert selected.json()[0]["payment_id"] == str(ids[0])


@pytest.mark.asyncio
async def test_transaction_period_filter(client, session_factory):
    from models import Transaction

    async with session_factory() as session:
        session.add_all([
            Transaction(payment_id=uuid4(), amount=Decimal("10"), status="COMPLETED", currency="RUB", event_type="x", event_timestamp=datetime(2026, 1, 1, tzinfo=UTC)),
            Transaction(payment_id=uuid4(), amount=Decimal("20"), status="COMPLETED", currency="RUB", event_type="x", event_timestamp=datetime(2026, 1, 2, tzinfo=UTC)),
        ])
        await session.commit()
    response = await client.get(f"{BASE}/transactions", params={"date_from": "2026-01-02", "date_to": "2026-01-02"})
    assert response.status_code == 200
    assert len(response.json()) == 1


@pytest.mark.asyncio
async def test_unknown_transaction_returns_404(client):
    response = await client.get(f"{BASE}/transactions/{uuid4()}")
    assert response.status_code == 404
