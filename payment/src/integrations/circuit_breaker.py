import time
import asyncio
from collections import deque
from functools import wraps


class CircuitBreaker:

    def __init__(
        self,
        failure_threshold=0.20,
        window_size=100,
        minimum_requests=20,
        recovery_timeout=10,
    ):
        self.failure_threshold = failure_threshold
        self.window_size = window_size
        self.minimum_requests = minimum_requests
        self.recovery_timeout = recovery_timeout
        self.results = deque(maxlen=window_size)
        self.state = "CLOSED"
        self.last_failure_time = None
        self.lock = asyncio.Lock()
        self.probe_in_progress = False

    def __call__(self, func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            async with self.lock:
                if self.state == "OPEN":
                    if (
                        time.monotonic() - self.last_failure_time
                        < self.recovery_timeout
                    ):
                        raise Exception("Circuit Breaker is OPEN")
                    self.state = "HALF_OPEN"
                if self.state == "HALF_OPEN":
                    if self.probe_in_progress:
                        raise Exception("Circuit Breaker is HALF_OPEN")
                    self.probe_in_progress = True
            try:
                result = await func(*args, **kwargs)
                async with self.lock:
                    self.results.append(0)
                    if self.state == "HALF_OPEN":
                        self.state = "CLOSED"
                        self.results.clear()
                        self.probe_in_progress = False
                return result
            except Exception:
                async with self.lock:
                    self.results.append(1)
                    if self.state == "HALF_OPEN":
                        self.state = "OPEN"
                        self.last_failure_time = time.monotonic()
                        self.probe_in_progress = False
                    else:
                        error_rate = sum(self.results) / len(self.results)

                        if (
                            len(self.results) >= self.minimum_requests
                            and error_rate >= self.failure_threshold
                        ):
                            self.state = "OPEN"
                            self.last_failure_time = time.monotonic()

                raise

        return wrapper



breaker = CircuitBreaker(
    failure_threshold=0.20,
    window_size=100,
    minimum_requests=20,
    recovery_timeout=10
)
