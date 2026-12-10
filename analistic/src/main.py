from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import RedirectResponse

from api import router

import asyncio as io


@asynccontextmanager
async def lifespan():
    # io.create_tasks()
    yield


app = FastAPI(lifespan=lifespan)
app.include_router(router)


@app.get("/")
async def root():
    return RedirectResponse("/docs")
