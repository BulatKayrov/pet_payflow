from datetime import date
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from core.database_helper import get_session
from schemas.analytics_summary import AnalyticsSummary
from schemas.transaction import TransactionResponse
from services.analytics import AnalyticsService

router = APIRouter()
SessionDependency = Annotated[AsyncSession, Depends(get_session)]


@router.get("/summary", response_model=AnalyticsSummary)
async def get_summary(
    session: SessionDependency,
    date_from: date | None = Query(
        default=None, description="Начальная дата события включительно (UTC)"
    ),
    date_to: date | None = Query(
        default=None, description="Конечная дата события включительно (UTC)"
    ),
    currency: str | None = Query(default=None, min_length=3, max_length=3),
):
    if date_from and date_to and date_from > date_to:
        raise HTTPException(
            status_code=422, detail="Дата date_from должна быть не позже даты date_to."
        )
    return await AnalyticsService(session).get_summary(date_from, date_to, currency)


@router.get("/transactions", response_model=list[TransactionResponse])
async def list_transactions(
    session: SessionDependency,
    limit: int = Query(default=50, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    status: str | None = Query(default=None),
    currency: str | None = Query(default=None, min_length=3, max_length=3),
    date_from: date | None = Query(
        default=None, description="Начальная дата события включительно (UTC)"
    ),
    date_to: date | None = Query(
        default=None, description="Конечная дата события включительно (UTC)"
    ),
):
    if date_from and date_to and date_from > date_to:
        raise HTTPException(
            status_code=422, detail="Дата date_from должна быть не позже даты date_to."
        )
    return await AnalyticsService(session).list_transactions(
        limit, offset, status, currency, date_from, date_to
    )


@router.get("/transactions/{payment_id}", response_model=TransactionResponse)
async def get_transaction(payment_id: UUID, session: SessionDependency):
    transaction = await AnalyticsService(session).get_transaction(payment_id)
    if transaction is None:
        raise HTTPException(status_code=404, detail="Transaction Не найден")
    return transaction
