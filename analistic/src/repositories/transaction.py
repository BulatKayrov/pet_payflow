from models import Transaction


class SQLAlchemyTransactionRepository:
    def __init__(self, session):
        self.session = session

    async def create(self, data):
        obj = Transaction(**data)
        self.session.add(obj)
        await self.session.flush()
        return obj
