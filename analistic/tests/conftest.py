import os

os.environ.update({"POSTGRES_HOST": os.getenv("TEST_POSTGRES_HOST", "localhost"), "POSTGRES_PORT": os.getenv("TEST_POSTGRES_PORT", "55433"), "POSTGRES_DB": "analistic_test", "POSTGRES_USER": "test", "POSTGRES_PASSWORD": "test", "REDIS_URL": "redis://localhost:6399/0"})

from pathlib import Path
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool
from sqlalchemy import text

from core.config import settings
from core.database_helper import get_session
from main import app

SRC_DIR = Path(__file__).resolve().parents[1] / "src"


@pytest.fixture(scope="session")
def migrated_db():
    assert settings.POSTGRES_DB == "analistic_test", "Tests must use the isolated database"
    command.upgrade(Config(str(SRC_DIR / "alembic.ini")), "head")


@pytest.fixture(scope="session")
async def test_engine(migrated_db):
    engine = create_async_engine(settings.db_url, poolclass=NullPool)
    yield engine
    await engine.dispose()


@pytest.fixture(autouse=True)
async def clean_tables(test_engine):
    async with test_engine.begin() as connection:
        await connection.execute(text("TRUNCATE transactions, processed_events CASCADE"))
    yield
    async with test_engine.begin() as connection:
        await connection.execute(text("TRUNCATE transactions, processed_events CASCADE"))


@pytest.fixture
async def db_session(test_engine):
    connection = await test_engine.connect()
    outer_transaction = await connection.begin()
    session = async_sessionmaker(
        bind=connection,
        expire_on_commit=False,
        join_transaction_mode="create_savepoint",
    )()
    try:
        yield session
    finally:
        await session.close()
        await outer_transaction.rollback()
        await connection.close()


@pytest.fixture(scope="session")
def session_factory(test_engine):
    return async_sessionmaker(test_engine, expire_on_commit=False)


@pytest.fixture(autouse=True)
def mock_redis(mocker):
    redis = mocker.patch("core.redis_cache.redis_client")
    redis.get = AsyncMock(return_value=None)
    redis.setex = AsyncMock()
    redis.incr = AsyncMock(return_value=1)
    mocker.patch("services.analytics.redis_client", redis)
    return redis


@pytest.fixture
async def client(test_engine, mocker):
    mocker.patch("main.PaymentEventConsumer")
    connection = await test_engine.connect()
    outer_transaction = await connection.begin()

    async def override_get_session():
        session = async_sessionmaker(
            bind=connection,
            expire_on_commit=False,
            join_transaction_mode="create_savepoint",
        )()
        try:
            yield session
        finally:
            await session.close()

    app.dependency_overrides[get_session] = override_get_session
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()
    await outer_transaction.rollback()
    await connection.close()


@pytest.fixture
def payment_event():
    def make(**overrides):
        data = {"event_id": str(uuid4()), "payment_id": str(uuid4()), "event_type": "payment.completed", "amount": "25.50", "currency": "RUB", "status": "COMPLETED", "timestamp": "2026-12-12T12:00:00+00:00"}
        data.update(overrides)
        return data
    return make
