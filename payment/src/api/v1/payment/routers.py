from fastapi import APIRouter, BackgroundTasks

from integrations.provider_client import PaymentProviderClient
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
    print(res.uuid)
    background_tasks.add_task(PaymentProviderClient.fetch_data, str(res.uuid), service)
    return res


@router.get("/{uuid}")
async def get_payment(uuid: str, service: payment_service) -> ResponsePayments:
    """Возвращаем детали платежа"""
    return await service.get_by_uuid(uuid=uuid)


@router.get("/outbox/records")
async def get_outbox_records(service: payment_service):
    return await service.get_all_obx()
