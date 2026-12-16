from pathlib import Path
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from core.config import settings
from core.database.helper import get_session
from main import app

SRC_DIR = Path(__file__).resolve().parents[2] / "src"


@pytest.fixture(scope="session")
def migrated_db():
    assert settings.POSTGRES_DB.endswith("_test"), "тесты должны работать только с тестовой БД"
    command.upgrade(Config(str(SRC_DIR / "alembic.ini")), "head")


@pytest.fixture(scope="session")
async def engine(migrated_db):
    engine = create_async_engine(settings.db_url, poolclass=NullPool)
    yield engine
    await engine.dispose()


@pytest.fixture(scope="session")
def session_factory(engine):
    return async_sessionmaker(engine, expire_on_commit=False)


@pytest.fixture(autouse=True)
async def clean_tables(engine):
    yield
    async with engine.begin() as conn:
        await conn.execute(text("TRUNCATE payments, outbox_events CASCADE"))


@pytest.fixture
def provider_mock(mocker, session_factory) -> AsyncMock:
    mocker.patch("services.payment_processing.session_factory", session_factory)
    return mocker.patch(
        "services.payment_processing.PaymentProviderClient.fetch_data",
        new_callable=AsyncMock,
    )


@pytest.fixture
async def client(session_factory, provider_mock):
    async def override_get_session():
        async with session_factory() as session:
            yield session

    app.dependency_overrides[get_session] = override_get_session
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()


@pytest.fixture
def payment_payload():

    def make(**overrides) -> dict:
        data = {
            "amount": "100.50",
            "currency": "RUB",
            "description": "test payment",
            "idempotency_key": uuid4().hex,
        }
        data.update(overrides)
        return data

    return make
