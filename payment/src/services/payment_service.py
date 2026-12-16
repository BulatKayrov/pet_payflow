from datetime import datetime
from enum import StrEnum
from uuid import UUID

import structlog
from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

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

    async def create_payment(self, data: CreatePayments) -> tuple[ResponsePayments, bool]:
        async with self.session.begin():
            payment, created = await self.repository.get_or_create(data)
            return ResponsePayments.model_validate(payment), created

    async def get_by_uuid(self, uuid: UUID) -> ResponsePayments:
        res = await self.repository.get_payment_by_uuid(uuid)
        if not res:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Payment not found"
            )
        return ResponsePayments.model_validate(obj=res)

    async def update_status(self, uuid: UUID, error: bool, claimed_at: datetime) -> None:
        async with self.session.begin():
            payment_result = await self.repository.update_payment_status(
                uuid, error, claimed_at
            )
            if payment_result is None:
                logger.info("payment.stale_result_ignored", payment_id=str(uuid))
                return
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
            payment_id=str(uuid),
            status=payment_result.status.value,
            outbox_event_id=str(out_result.uuid),
            event_type=out_result.event_type,
        )
