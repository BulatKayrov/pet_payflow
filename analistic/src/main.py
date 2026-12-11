import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import RedirectResponse

from api import router
from consumer.payment_event_consumer import PaymentEventConsumer
from core.database_helper import engine
from core.redis_cache import close_redis


@asynccontextmanager
async def lifespan(app):
    consumer = PaymentEventConsumer()
    await consumer.start()
    shutdown_event = asyncio.Event()
    app.state.payment_consumer = consumer
    task = asyncio.create_task(consumer.run_loop(shutdown_event))
    app.state.consumer_task = task
    try:
        yield
    finally:
        shutdown_event.set()
        try:
            await task
        finally:
            try:
                await consumer.stop()
            finally:
                try:
                    await close_redis()
                finally:
                    await engine.dispose()


app = FastAPI(lifespan=lifespan)
app.include_router(router)


@app.get("/")
async def root():
    return RedirectResponse("/docs")
