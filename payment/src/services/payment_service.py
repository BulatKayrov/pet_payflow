from enum import StrEnum
from typing import TYPE_CHECKING

import structlog
from fastapi import HTTPException
from sqlalchemy import update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import status

from api.v1.payment.schemas import CreatePayments, ResponsePayments
from repositories.payments import SQLAlchemyPaymentRepository
from repositories.outbox import SQLAlchemyOutboxRepository

logger = structlog.get_logger(__name__)


class PaymentType(StrEnum):
    payment_completed = "payment.completed"
    payment_failed = "payment.failed"


class PaymentsService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.repository = SQLAlchemyPaymentRepository(session=session)
        self.outbox_repo = SQLAlchemyOutboxRepository(session=session)

    async def create_payment(self, data: CreatePayments) -> ResponsePayments:
        try:
            res = await self.repository.create(data)
        except IntegrityError:
            logger.warning(
                "payment.duplicate_idempotency_key",
                idempotency_key=data.idempotency_key,
            )
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Чуваак, такой ключ уже есть. Го другой плиз",
            )
        await self.session.commit()
        return ResponsePayments.model_validate(obj=res)

    async def get_by_uuid(self, uuid: str) -> ResponsePayments:
        res = await self.repository.get_payment_by_uuid(uuid)
        if not res:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Payment not found"
            )
        return ResponsePayments.model_validate(obj=res)

    async def update_status(self, uuid: str, error: bool) -> None:
        async with self.session.begin():
            payment_result = await self.repository.update_payment_status(uuid, error)
            out_result = await self.outbox_repo.create(
                event_type=(
                    PaymentType.payment_failed.value
                    if error
                    else PaymentType.payment_completed.value
                ),
                payload=ResponsePayments.model_validate(obj=payment_result).model_dump(
                    mode="json"
                ),
            )
        logger.info(
            "payment.status_updated",
            payment_id=uuid,
            status=payment_result.status.value,
            outbox_event_id=str(out_result.uuid),
            event_type=out_result.event_type,
        )

    async def get_all_obx(self):
        return await self.outbox_repo.get_all()
