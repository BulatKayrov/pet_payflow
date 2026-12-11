from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import RedirectResponse

from api import router

import asyncio

from consumer.payment_event_consumer import PaymentEventConsumer
from core.redis_cache import close_redis


@asynccontextmanager
async def lifespan(app):
    consumer = PaymentEventConsumer()
    await consumer.start()
    task = asyncio.create_task(consumer.run_loop())
    yield
    task.cancel()
    await consumer.stop()
    await close_redis()


app = FastAPI(lifespan=lifespan)
app.include_router(router)


@app.get("/")
async def root():
    return RedirectResponse("/docs")
