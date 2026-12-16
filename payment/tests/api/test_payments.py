from decimal import Decimal
from uuid import UUID, uuid4

import pytest
from sqlalchemy import func, select

from core.database.models import Payments, StatusEnum

URL = "/api/v1/payments"


async def count_payments(session_factory, **filters) -> int:
    async with session_factory() as session:
        stmt = select(func.count()).select_from(Payments).filter_by(**filters)
        return await session.scalar(stmt)


async def test_create_payment_happy_path(client, payment_payload, session_factory, provider_mock):
    payload = payment_payload(amount="250.75", currency="USD")

    response = await client.post(URL, json=payload)

    assert response.status_code == 201
    body = response.json()
    payment_id = UUID(body["uuid"])
    assert Decimal(body["amount"]) == Decimal("250.75")
    assert body["currency"] == "USD"
    assert body["status"] == StatusEnum.PENDING
    assert body["description"] == payload["description"]
    assert body["idempotency_key"] == payload["idempotency_key"]

    async with session_factory() as session:
        payment = await session.get(Payments, payment_id)
    assert payment is not None
    assert payment.amount == Decimal("250.75")

    provider_mock.assert_awaited_once_with(str(payment_id))


async def test_get_payment_by_id(client, payment_payload):
    created = (await client.post(URL, json=payment_payload())).json()

    response = await client.get(f"{URL}/{created['uuid']}")

    assert response.status_code == 200
    assert response.json() == {**created, "status": StatusEnum.COMPLETED}


async def test_get_nonexistent_payment_returns_404(client):
    response = await client.get(f"{URL}/{uuid4()}")

    assert response.status_code == 404
    assert response.json() == {"detail": "Payment not found"}


async def test_same_idempotency_key_does_not_create_duplicate(
    client, payment_payload, session_factory, provider_mock
):
    payload = payment_payload(idempotency_key="order-42")

    first = await client.post(URL, json=payload)
    second = await client.post(URL, json=payload)

    assert first.status_code == 201
    assert second.status_code == 200
    assert second.json() == {**first.json(), "status": StatusEnum.COMPLETED}
    assert await count_payments(session_factory, idempotency_key="order-42") == 1
    # повторный запрос не уходит к провайдеру
    provider_mock.assert_awaited_once()


@pytest.mark.parametrize(
    "overrides",
    [
        pytest.param({"amount": "-100"}, id="negative-amount"),
        pytest.param({"amount": "0"}, id="zero-amount"),
        pytest.param({"currency": "BTC"}, id="unsupported-currency"),
        pytest.param({"currency": "rub"}, id="lowercase-currency"),
        pytest.param({"currency": ""}, id="empty-currency"),
    ],
)
async def test_invalid_payment_returns_422(
    client, payment_payload, session_factory, provider_mock, overrides
):
    response = await client.post(URL, json=payment_payload(**overrides))

    assert response.status_code == 422
    field = next(iter(overrides))
    assert any(err["loc"] == ["body", field] for err in response.json()["detail"])
    assert await count_payments(session_factory) == 0
    provider_mock.assert_not_awaited()
