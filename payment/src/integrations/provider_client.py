import httpx
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential_jitter,
    retry_if_exception,
)


result_tasks = {}


def is_retryable(exc: Exception) -> bool:
    if isinstance(exc, (httpx.TimeoutException, httpx.TransportError)):
        return True
    if isinstance(exc, httpx.HTTPStatusError):
        return exc.response.status_code in (429, 502, 503, 504)
    return False


class PaymentProviderClient:
    url = "http://mock_provider:9999/process-payment"

    @classmethod
    @retry(
        reraise=True,
        stop=stop_after_attempt(3),
        wait=wait_exponential_jitter(initial=1, max=30),
        retry=retry_if_exception(is_retryable),
    )
    async def _request(cls):
        async with httpx.AsyncClient() as client:
            response = await client.post(url=cls.url, timeout=5)
            response.raise_for_status()
            return True

    @classmethod
    async def fetch_data(cls, payment_uuid: str):
        try:
            await cls._request()
            result_tasks[payment_uuid] = {"status": "ok", "error": "ok"}
        except Exception as exc:
            result_tasks[payment_uuid] = {"status": "failed", "error": repr(exc)}
