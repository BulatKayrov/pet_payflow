from _testcapi import awaitType
from fastapi import APIRouter

from .dependencies import payment_service
from .schemas import CreatePayments, ResponsePayments

router = APIRouter()


@router.post("")
async def create_payment(
    data: CreatePayments,
    service: payment_service,
) -> ResponsePayments:
    return await service.create(data=data)


@router.get("/{uuid}")
async def get_payment(uuid: str, service: payment_service):
    return await service.get_by_uuid(uuid=uuid)
