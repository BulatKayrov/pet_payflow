from fastapi import APIRouter, BackgroundTasks

from integrations.provider_client import PaymentProviderClient, result_tasks
from .dependencies import payment_service
from .schemas import CreatePayments, ResponsePayments

router = APIRouter()


@router.post("")
async def create_payment(
    data: CreatePayments,
    service: payment_service,
    background_tasks: BackgroundTasks,
) -> ResponsePayments:
    """Принимаем платеж"""
    res = await service.create_payment(data=data)
    background_tasks.add_task(PaymentProviderClient.fetch_data, str(res.uuid))
    return res


@router.get("/results")
async def get_results():
    return result_tasks


@router.get("/{uuid}")
async def get_payment(uuid: str, service: payment_service) -> ResponsePayments:
    """Возвращаем детали платежа"""
    return await service.get_by_uuid(uuid=uuid)
