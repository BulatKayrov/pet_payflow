from repositories.processed_events import SQLAlchemyProcessedEventsRepository
from repositories.transaction import SQLAlchemyTransactionRepository


class TransactionService:
    def __init__(self, session):
        self.session = session
        self.transaction_repo = SQLAlchemyTransactionRepository(session)
        self.processed_events_repo = SQLAlchemyProcessedEventsRepository(session)

    async def process_event(self, event_id, transaction_data):
        if await self.processed_events_repo.exists(event_id):
            return False

        await self.transaction_repo.create(transaction_data)
        await self.processed_events_repo.create(event_id)
        await self.session.commit()
        return True
