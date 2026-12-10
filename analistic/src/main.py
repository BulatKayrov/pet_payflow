from fastapi import FastAPI
from fastapi.responses import RedirectResponse

from api import router

app = FastAPI()
app.include_router(router)

@app.get("/")
async def root():
    return RedirectResponse("/docs")


