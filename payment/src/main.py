import asyncio
import time
import uuid
from contextlib import asynccontextmanager

import structlog
from aiokafka.admin import AIOKafkaAdminClient, NewTopic
from aiokafka.errors import TopicAlreadyExistsError
from fastapi import FastAPI, Request
from fastapi.responses import RedirectResponse

from core.config import settings
from core.logging import configure_logging

configure_logging(level=settings.LOG_LEVEL, json_logs=settings.LOG_JSON)

from api import router  # noqa: E402
from core.database.helper import session  # noqa: E402
from integrations.kafka.producer import KafkaProducer  # noqa: E402
from integrations.kafka.worker import OutboxWorker  # noqa: E402
from services.payment_processing import recover_payments  # noqa: E402

logger = structlog.get_logger(__name__)


@asynccontextmanager
async def lifespan(app):
    logger.info(
        "app.starting",
        postgres=f"{settings.POSTGRES_HOST}:{settings.POSTGRES_PORT}/{settings.POSTGRES_DB}",
        kafka=settings.BOOTSTRAP_SERVERS,
    )

    kafka = KafkaProducer(
        bootstrap_servers=settings.BOOTSTRAP_SERVERS,
    )

    await kafka.start()
    logger.info("kafka.producer_started")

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
        logger.info("kafka.topic_ensured", topic="payments")
    except TopicAlreadyExistsError:
        logger.info("kafka.topic_already_exists", topic="payments")
    finally:
        await admin.close()

    worker = OutboxWorker(
        session_factory=session,
        kafka=kafka,
    )

    tasks = [
        asyncio.create_task(worker.run(), name="outbox"),
        asyncio.create_task(recover_payments(), name="payment-recovery"),
    ]
    app.state.kafka = kafka
    logger.info("app.started")
    try:
        yield
    finally:
        logger.info("app.stopping")
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        await kafka.stop()
        logger.info("app.stopped")


app = FastAPI(lifespan=lifespan)


@app.middleware("http")
async def logging_context_middleware(request: Request, call_next):
    """Привязывает request_id ко всем логам запроса (включая фоновые задачи)."""
    structlog.contextvars.clear_contextvars()
    request_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex
    structlog.contextvars.bind_contextvars(
        request_id=request_id,
        method=request.method,
        path=request.url.path,
    )
    started = time.perf_counter()
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    if not request.url.path.startswith("/v1/health"):
        logger.info(
            "http.request",
            status_code=response.status_code,
            duration_ms=round((time.perf_counter() - started) * 1000),
        )
    return response


app.include_router(router)


@app.get("/")
async def root():
    return RedirectResponse("/docs")
