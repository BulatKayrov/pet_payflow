import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import RedirectResponse

from api import router
from core.config import settings
from core.database.helper import session
from integrations.kafka.producer import KafkaProducer
from integrations.kafka.worker import OutboxWorker


@asynccontextmanager
async def lifespan(app):
    from aiokafka.admin import AIOKafkaAdminClient, NewTopic

    kafka = KafkaProducer(
        bootstrap_servers=settings.BOOTSTRAP_SERVERS,
    )

    await kafka.start()

    admin = AIOKafkaAdminClient(
        bootstrap_servers=settings.BOOTSTRAP_SERVERS,
    )

    await admin.start()
    try:
        await admin.create_topics(
            [
                NewTopic(
                    name="payments",
                    num_partitions=1,
                    replication_factor=1,
                )
            ]
        )
    except TopicAlreadyExistsError:
        pass
    finally:
        await admin.close()

    worker = OutboxWorker(
        session_factory=session,
        kafka=kafka,
    )

    task = asyncio.create_task(worker.run())

    app.state.kafka = kafka
    yield
    task.cancel()

    try:
        await task
    except asyncio.CancelledError:
        pass

    await kafka.stop()


app = FastAPI(lifespan=lifespan)
app.include_router(router)


@app.get("/")
async def root():
    return RedirectResponse("/docs")
