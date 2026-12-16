import asyncio
from uuid import UUID

import httpx
import structlog

from core.database.helper import session as session_factory
from integrations.circuit_breaker import CircuitBreakerOpenError
from integrations.provider_client import PaymentProviderClient
from repositories.payments import SQLAlchemyPaymentRepository
from services.payment_service import PaymentsService

logger = structlog.get_logger(__name__)


async def process_payment(payment_id: UUID | None = None) -> bool:
    async with session_factory.begin() as session:
        claim = await SQLAlchemyPaymentRepository(session).claim_for_processing(payment_id)
    if claim is None:
        return False

    uuid, claimed_at = claim
    with structlog.contextvars.bound_contextvars(payment_id=str(uuid)):
        logger.info("payment.processing_started", recovery=payment_id is None)
        try:
            await PaymentProviderClient.fetch_data(str(uuid))
        except (CircuitBreakerOpenError, httpx.TransportError) as exc:
            logger.warning("payment.processing_deferred", error=type(exc).__name__)
            return True
        except httpx.HTTPStatusError as exc:
            code = exc.response.status_code
            if code >= 500 or code in (408, 429):
                logger.warning("payment.processing_deferred", status_code=code)
                return True
            logger.error("payment.provider_rejected", status_code=code)
            failed = True
        else:
            failed = False

        async with session_factory() as session:
            await PaymentsService(session).update_status(uuid, failed, claimed_at)
        return True


async def recover_payments() -> None:
    while True:
        try:
            if await process_payment():
                continue
        except Exception:
            logger.exception("payment.recovery_failed")
        await asyncio.sleep(5)
