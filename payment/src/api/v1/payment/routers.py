import structlog
from fastapi import APIRouter, BackgroundTasks, status

from integrations.circuit_breaker import CircuitBreakerOpenError
from integrations.provider_client import PaymentProviderClient
from .dependencies import payment_service
from .schemas import CreatePayments, ResponsePayments

router = APIRouter()
logger = structlog.get_logger(__name__)


async def process_payment(uuid: str, service) -> None:
    """Фоновая отправка платежа провайдеру (ретраи + Circuit Breaker внутри)."""
    with structlog.contextvars.bound_contextvars(payment_id=uuid):
        logger.info("payment.processing_started")
        try:
            await PaymentProviderClient.fetch_data(uuid, service)
        except CircuitBreakerOpenError:
            logger.error("payment.processing_rejected_by_circuit_breaker")
        except Exception as exc:
            logger.error("payment.processing_failed", error=exc.__class__.__name__)
        else:
            logger.info("payment.processing_finished")


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_payment(
    data: CreatePayments,
    service: payment_service,
    background_tasks: BackgroundTasks,
) -> ResponsePayments:
    """Принимаем платеж"""
    res = await service.create_payment(data=data)
    logger.info(
        "payment.created",
        payment_id=str(res.uuid),
        idempotency_key=res.idempotency_key,
        amount=str(res.amount),
        currency=res.currency,
    )
    background_tasks.add_task(process_payment, str(res.uuid), service)
    return res


@router.get("/{uuid}")
async def get_payment(uuid: str, service: payment_service) -> ResponsePayments:
    """Возвращаем детали платежа"""
    return await service.get_by_uuid(uuid=uuid)


@router.get("/outbox/records")
async def get_outbox_records(service: payment_service):
    return await service.get_all_obx()
