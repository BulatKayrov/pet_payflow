import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

import integrations.circuit_breaker as cb_module
from integrations.circuit_breaker import CircuitBreaker, CircuitBreakerOpenError

RECOVERY_TIMEOUT = 10
MIN_REQUESTS = 4


class FakeClock:

    def __init__(self):
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds


@pytest.fixture
def clock(monkeypatch) -> FakeClock:
    clock = FakeClock()
    monkeypatch.setattr(cb_module, "time", SimpleNamespace(monotonic=clock))
    return clock


@pytest.fixture
def breaker(clock) -> CircuitBreaker:
    return CircuitBreaker(
        name="test",
        failure_threshold=0.5,
        window_size=10,
        minimum_requests=MIN_REQUESTS,
        recovery_timeout=RECOVERY_TIMEOUT,
    )


@pytest.fixture
def service() -> AsyncMock:
    return AsyncMock(return_value="ok")


@pytest.fixture
def protected(breaker, service):
    @breaker
    async def call():
        return await service()

    return call


async def fail_times(protected, service, n: int) -> None:
    service.side_effect = RuntimeError("provider down")
    for _ in range(n):
        with pytest.raises(RuntimeError):
            await protected()
    service.side_effect = None


async def open_breaker(breaker, protected, service) -> None:
    await fail_times(protected, service, MIN_REQUESTS)
    assert breaker.state == "OPEN"


async def test_closed_to_open_when_failure_threshold_exceeded(breaker, protected, service):
    await protected()
    await protected()
    await fail_times(protected, service, 2)  # 2 из 4 = 50% >= порога 50%

    assert breaker.state == "OPEN"


async def test_stays_closed_below_minimum_requests(breaker, protected, service):
    await fail_times(protected, service, MIN_REQUESTS - 1)  # 100% ошибок, но мало запросов

    assert breaker.state == "CLOSED"


async def test_stays_closed_when_error_rate_below_threshold(breaker, protected, service):
    for _ in range(3):
        await protected()
    await fail_times(protected, service, 1)  # 1 из 4 = 25% < 50%

    assert breaker.state == "CLOSED"


async def test_open_rejects_calls_without_calling_service(breaker, protected, service):
    await open_breaker(breaker, protected, service)
    calls_before = service.await_count

    for _ in range(3):
        with pytest.raises(CircuitBreakerOpenError):
            await protected()

    assert service.await_count == calls_before
    assert breaker.state == "OPEN"


async def test_open_keeps_rejecting_until_recovery_timeout(breaker, protected, service, clock):
    await open_breaker(breaker, protected, service)
    calls_before = service.await_count

    clock.advance(RECOVERY_TIMEOUT - 0.1)
    with pytest.raises(CircuitBreakerOpenError):
        await protected()

    assert service.await_count == calls_before


async def test_open_to_half_open_after_recovery_timeout(breaker, protected, service, clock):
    await open_breaker(breaker, protected, service)
    clock.advance(RECOVERY_TIMEOUT)

    state_during_call = None

    async def capture_state():
        nonlocal state_during_call
        state_during_call = breaker.state
        return "ok"

    service.side_effect = capture_state
    await protected()

    assert state_during_call == "HALF_OPEN"  # пробный запрос выполнен в HALF_OPEN


async def test_half_open_allows_only_one_probe(breaker, protected, service, clock):
    await open_breaker(breaker, protected, service)
    clock.advance(RECOVERY_TIMEOUT)

    release = asyncio.Event()

    async def slow_probe():
        await release.wait()
        return "ok"

    service.side_effect = slow_probe
    probe = asyncio.create_task(protected())
    await asyncio.sleep(0)  # пробный запрос стартовал и ждёт
    assert breaker.state == "HALF_OPEN"

    with pytest.raises(CircuitBreakerOpenError):
        await protected()

    release.set()
    assert await probe == "ok"


async def test_half_open_success_closes_breaker(breaker, protected, service, clock):
    await open_breaker(breaker, protected, service)
    clock.advance(RECOVERY_TIMEOUT)

    assert await protected() == "ok"

    assert breaker.state == "CLOSED"
    assert len(breaker.results) == 0  # статистика окна сброшена
    calls_before = service.await_count
    await protected()
    assert service.await_count == calls_before + 1  # запросы снова проходят


async def test_half_open_failure_reopens_breaker(breaker, protected, service, clock):
    await open_breaker(breaker, protected, service)
    clock.advance(RECOVERY_TIMEOUT)

    await fail_times(protected, service, 1)

    assert breaker.state == "OPEN"
    with pytest.raises(CircuitBreakerOpenError):
        await protected()
