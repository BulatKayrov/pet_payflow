import time
import asyncio
from collections import deque
from functools import wraps

import structlog

logger = structlog.get_logger(__name__)


class CircuitBreakerOpenError(Exception):
    """Вызов отклонён Circuit Breaker'ом без обращения к сервису."""


class CircuitBreaker:

    def __init__(
        self,
        name="default",
        failure_threshold=0.20,
        window_size=100,
        minimum_requests=20,
        recovery_timeout=10,
    ):
        self.name = name
        self.failure_threshold = failure_threshold
        self.window_size = window_size
        self.minimum_requests = minimum_requests
        self.recovery_timeout = recovery_timeout
        self.results = deque(maxlen=window_size)
        self.state = "CLOSED"
        self.last_failure_time = None
        self.lock = asyncio.Lock()
        self.probe_in_progress = False
        self.log = logger.bind(breaker=name)

    @property
    def error_rate(self) -> float:
        return sum(self.results) / len(self.results) if self.results else 0.0

    def _set_state(self, new_state: str, reason: str) -> None:
        old_state, self.state = self.state, new_state
        log_method = self.log.error if new_state == "OPEN" else self.log.warning
        log_method(
            "circuit_breaker.state_changed",
            from_state=old_state,
            to_state=new_state,
            reason=reason,
            error_rate=round(self.error_rate, 3),
            window=len(self.results),
        )

    def __call__(self, func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            async with self.lock:
                if self.state == "OPEN":
                    elapsed = time.monotonic() - self.last_failure_time
                    if elapsed < self.recovery_timeout:
                        self.log.warning(
                            "circuit_breaker.call_rejected",
                            state="OPEN",
                            retry_in_sec=round(self.recovery_timeout - elapsed, 1),
                        )
                        raise CircuitBreakerOpenError(
                            f"Circuit Breaker '{self.name}' в OPEN"
                        )
                    self._set_state("HALF_OPEN", reason="recovery_timeout_elapsed")
                is_probe = self.state == "HALF_OPEN"
                if is_probe:
                    if self.probe_in_progress:
                        self.log.warning(
                            "circuit_breaker.call_rejected",
                            state="HALF_OPEN",
                            reason="probe_in_progress",
                        )
                        raise CircuitBreakerOpenError(
                            f"Circuit Breaker '{self.name}' в HALF_OPEN"
                        )
                    self.probe_in_progress = True
                    self.log.info("circuit_breaker.probe_started")
            try:
                result = await func(*args, **kwargs)
                async with self.lock:
                    self.results.append(0)
                    if is_probe:
                        self.results.clear()
                        self.probe_in_progress = False
                        self._set_state("CLOSED", reason="probe_succeeded")
                return result
            except asyncio.CancelledError:
                if is_probe:
                    async with self.lock:
                        self.probe_in_progress = False
                        self.log.info("circuit_breaker.probe_cancelled")
                raise
            except Exception as exc:
                async with self.lock:
                    self.results.append(1)
                    self.log.info(
                        "circuit_breaker.failure_recorded",
                        state=self.state,
                        error=exc.__class__.__name__,
                        error_rate=round(self.error_rate, 3),
                        window=len(self.results),
                        minimum_requests=self.minimum_requests,
                    )
                    if is_probe:
                        self.last_failure_time = time.monotonic()
                        self.probe_in_progress = False
                        self._set_state("OPEN", reason="probe_failed")
                    elif (
                        self.state == "CLOSED"
                        and len(self.results) >= self.minimum_requests
                        and self.error_rate >= self.failure_threshold
                    ):
                        self.last_failure_time = time.monotonic()
                        self._set_state("OPEN", reason="failure_threshold_exceeded")

                raise

        return wrapper


breaker = CircuitBreaker(
    name="payment_provider",
    failure_threshold=0.20,
    window_size=100,
    minimum_requests=20,
    recovery_timeout=10,
)
