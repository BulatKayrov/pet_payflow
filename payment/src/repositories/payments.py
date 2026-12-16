from datetime import datetime, timedelta
from uuid import UUID

from sqlalchemy import Result, func, select, update
from sqlalchemy.dialects.postgresql import insert

from api.v1.payment.schemas import CreatePayments

from core.database.models import Payments, StatusEnum


class SQLAlchemyPaymentRepository:
    def __init__(self, session):
        self.session = session

    async def get_or_create(self, data: CreatePayments) -> tuple[Payments, bool]:
        stmt = (
            insert(Payments)
            .values(**data.model_dump())
            .on_conflict_do_nothing(index_elements=[Payments.idempotency_key])
            .returning(Payments)
        )
        payment = await self.session.scalar(stmt)
        if payment is not None:
            return payment, True

        lookup = select(Payments).where(Payments.idempotency_key == data.idempotency_key)
        result = await self.session.execute(lookup)
        return result.scalar_one(), False

    async def get_payment_by_uuid(self, payment_uuid: UUID) -> Payments | None:
        stmt = select(Payments).where(Payments.uuid == payment_uuid)
        result: Result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def claim_for_processing(
        self, payment_id: UUID | None = None
    ) -> tuple[UUID, datetime] | None:
        """Забрать новый платёж по UUID или один пропущенный/зависший платёж."""
        candidate = select(Payments.uuid)
        if payment_id is not None:
            candidate = candidate.where(
                Payments.uuid == payment_id, Payments.status == StatusEnum.PENDING
            )
        else:
            candidate = candidate.where(
                (
                    (Payments.status == StatusEnum.PENDING)
                    & (Payments.updated_at < func.now() - timedelta(seconds=10))
                )
                | (
                    (Payments.status == StatusEnum.PROCESSING)
                    & (Payments.updated_at < func.now() - timedelta(minutes=2))
                )
            ).order_by(Payments.updated_at, Payments.uuid)

        candidate = candidate.limit(1).with_for_update(skip_locked=True)
        stmt = (
            update(Payments)
            .where(Payments.uuid == candidate.scalar_subquery())
            .values(status=StatusEnum.PROCESSING, updated_at=func.now())
            .returning(Payments.uuid, Payments.updated_at)
            .execution_options(synchronize_session=False)
        )
        row = (await self.session.execute(stmt)).one_or_none()
        return (row.uuid, row.updated_at) if row is not None else None

    async def update_payment_status(
        self, uuid: UUID, error: bool, claimed_at: datetime
    ) -> Payments | None:
        stmt = (
            update(Payments)
            .where(
                Payments.uuid == uuid,
                Payments.status == StatusEnum.PROCESSING,
                Payments.updated_at == claimed_at,
            )
            .values(
                status=StatusEnum.FAILED if error else StatusEnum.COMPLETED,
            )
            .returning(Payments)
        )
        res = await self.session.execute(stmt)
        return res.scalar_one_or_none()
