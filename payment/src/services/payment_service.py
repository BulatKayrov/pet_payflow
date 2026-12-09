from typing import TYPE_CHECKING

from fastapi import HTTPException
from sqlalchemy import update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import status

from api.v1.payment.schemas import CreatePayments, ResponsePayments
from repositories.payments import SQLAlchemyPaymentRepository


class PaymentsService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.repository = SQLAlchemyPaymentRepository(session=session)

    async def create_payment(self, data: CreatePayments) -> ResponsePayments:
        try:
            res = await self.repository.create(data)
        except IntegrityError:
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
        res = await self.repository.update_payment_status(uuid, error)
        await self.session.commit()
        print(res)
