import time

import httpx
import structlog
from tenacity import (
    RetryCallState,
    retry,
    stop_after_attempt,
    wait_exponential_jitter,
    retry_if_exception,
)

from integrations.circuit_breaker import breaker

logger = structlog.get_logger(__name__)

MAX_ATTEMPTS = 3


def is_retryable(exc: Exception) -> bool:
    if isinstance(exc, (httpx.TimeoutException, httpx.TransportError)):
        return True
    if isinstance(exc, httpx.HTTPStatusError):
        return exc.response.status_code in (429, 502, 503, 504)
    return False


def _describe_error(exc: BaseException | None) -> dict:
    if exc is None:
        return {}
    info = {"error": exc.__class__.__name__}
    if isinstance(exc, httpx.HTTPStatusError):
        info["status_code"] = exc.response.status_code
    return info


def _log_attempt(retry_state: RetryCallState) -> None:
    logger.info(
        "provider.attempt",
        attempt=retry_state.attempt_number,
        max_attempts=MAX_ATTEMPTS,
    )


def _log_retry(retry_state: RetryCallState) -> None:
    logger.warning(
        "provider.retry_scheduled",
        attempt=retry_state.attempt_number,
        max_attempts=MAX_ATTEMPTS,
        wait_sec=round(retry_state.next_action.sleep, 2),
        **_describe_error(retry_state.outcome.exception()),
    )


def _log_retries_exhausted(retry_state: RetryCallState):
    logger.error(
        "provider.retries_exhausted",
        attempts=retry_state.attempt_number,
        elapsed_sec=round(retry_state.seconds_since_start, 2),
        **_describe_error(retry_state.outcome.exception()),
    )
    # пробрасываем исходное исключение дальше (в Circuit Breaker)
    return retry_state.outcome.result()


class PaymentProviderClient:
    url = "http://mock_provider:9999/process-payment"

    @classmethod
    @breaker
    @retry(
        reraise=True,
        stop=stop_after_attempt(MAX_ATTEMPTS),
        wait=wait_exponential_jitter(initial=1, max=30),
        retry=retry_if_exception(is_retryable),
        before=_log_attempt,
        before_sleep=_log_retry,
        retry_error_callback=_log_retries_exhausted,
    )
    async def fetch_data(cls, uuid: str, service):
        async with httpx.AsyncClient() as client:
            started = time.perf_counter()
            try:
                response = await client.post(url=cls.url, timeout=5)
            except httpx.HTTPError as exc:
                logger.warning(
                    "provider.request_failed",
                    duration_ms=round((time.perf_counter() - started) * 1000),
                    retryable=is_retryable(exc),
                    **_describe_error(exc),
                )
                raise

            log = logger.bind(
                status_code=response.status_code,
                duration_ms=round((time.perf_counter() - started) * 1000),
            )
            try:
                response.raise_for_status()
                log.info("provider.response_ok")
                await service.update_status(uuid, False)
            except httpx.HTTPStatusError as exc:
                log.warning("provider.response_error", retryable=is_retryable(exc))
                await service.update_status(uuid, True)
                raise
