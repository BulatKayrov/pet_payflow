from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from core.database.helper import get_session
from services.payment_service import PaymentsService

async_session = Annotated[AsyncSession, Depends(get_session)]


def get_payment_service(session: async_session) -> PaymentsService:
    return PaymentsService(session=session)


payment_service = Annotated[PaymentsService, Depends(get_payment_service)]
