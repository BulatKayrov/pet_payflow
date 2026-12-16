from uuid import UUID

import structlog
from fastapi import APIRouter, BackgroundTasks, Response, status

from services.payment_processing import process_payment
from .dependencies import payment_service
from .schemas import CreatePayments, ResponsePayments

router = APIRouter()
logger = structlog.get_logger(__name__)


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    responses={status.HTTP_200_OK: {"model": ResponsePayments, "description": "Платёж уже создан"}},
)
async def create_payment(
    data: CreatePayments,
    service: payment_service,
    background_tasks: BackgroundTasks,
    response: Response,
) -> ResponsePayments:
    """Создаём платёж или возвращаем существующий по ключу идемпотентности."""
    res, created = await service.create_payment(data=data)
    if not created:
        response.status_code = status.HTTP_200_OK
        return res

    logger.info(
        "payment.created",
        payment_id=str(res.uuid),
        idempotency_key=res.idempotency_key,
        amount=str(res.amount),
        currency=res.currency,
    )
    background_tasks.add_task(process_payment, res.uuid)
    return res


@router.get("/{uuid}")
async def get_payment(uuid: UUID, service: payment_service) -> ResponsePayments:
    """Возвращаем детали платежа"""
    return await service.get_by_uuid(uuid=uuid)
