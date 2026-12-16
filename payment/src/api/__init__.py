from fastapi import APIRouter

from .v1 import router as v1_router
from .v1.health_check.routers import router as health_router

router = APIRouter()
router.include_router(v1_router, prefix="/api/v1")
router.include_router(health_router, prefix="/v1/health", tags=["health"])


@router.get("/ping", tags=["health"])
async def ping():
    return {"status": 200}
