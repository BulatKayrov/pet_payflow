import httpx
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential_jitter,
    retry_if_exception,
)

from api.v1.payment.dependencies import payment_service
from integrations.circuit_breaker import breaker


def is_retryable(exc: Exception) -> bool:
    if isinstance(exc, (httpx.TimeoutException, httpx.TransportError)):
        return True
    if isinstance(exc, httpx.HTTPStatusError):
        return exc.response.status_code in (429, 502, 503, 504)
    return False


class PaymentProviderClient:
    url = "http://mock_provider:9999/process-payment"

    @classmethod
    @breaker
    @retry(
        reraise=True,
        stop=stop_after_attempt(3),
        wait=wait_exponential_jitter(initial=1, max=30),
        retry=retry_if_exception(is_retryable),
    )
    async def fetch_data(cls, uuid: str, service):
        async with httpx.AsyncClient() as client:
            response = await client.post(url=cls.url, timeout=5)
            try:
                response.raise_for_status()
                await service.update_status(uuid, True)
            except httpx.HTTPStatusError as exc:
                await service.update_status(uuid, False)
