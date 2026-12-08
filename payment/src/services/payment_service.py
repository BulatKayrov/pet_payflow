from typing import TYPE_CHECKING

from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import status

from api.v1.payment.schemas import CreatePayments
from repositories.payments import SQLAlchemyPaymentRepository

if TYPE_CHECKING:
    from core.database.models import Payments


class PaymentsService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.repository = SQLAlchemyPaymentRepository(session=session)

    async def create(self, data: CreatePayments) -> "Payments":
        try:
            res = await self.repository.create(data)
        except IntegrityError:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Чуваак, такой ключ уже есть. Го другой плиз",
            )
        await self.session.commit()
        return res

    async def get_by_uuid(self, uuid: str) -> "Payments":
        res = await self.repository.get_payment_by_uuid(uuid)
        if not res:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Payment not found"
            )
        return res
