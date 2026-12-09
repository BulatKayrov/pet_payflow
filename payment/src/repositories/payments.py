from sqlalchemy import select, Result, update

from api.v1.payment.schemas import CreatePayments

from core.database.models import Payments, StatusEnum


class SQLAlchemyPaymentRepository:
    def __init__(self, session):
        self.session = session

    async def create(self, data: CreatePayments) -> Payments:
        payment = Payments(**data.model_dump())
        self.session.add(payment)
        await self.session.flush()
        return payment

    async def get_payment_by_uuid(self, payment_uuid) -> Payments | None:
        stmt = select(Payments).where(Payments.uuid == payment_uuid)
        result: Result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def update_payment_status(self, uuid: str, error: bool):
        stmt = (
            update(Payments)
            .where(Payments.uuid == uuid)
            .values(
                status=StatusEnum.FAILED if error else StatusEnum.COMPLETED,
            )
            .returning(Payments.uuid, Payments.status)
        )
        res = await self.session.execute(stmt)
        return res.scalar_one_or_none()
