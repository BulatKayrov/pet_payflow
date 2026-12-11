from fastapi import APIRouter

from .health.router import router as health_router
from .analytics.router import router as analytics_router


router = APIRouter()
router.include_router(health_router, tags=["health"], prefix="/health")
router.include_router(analytics_router, tags=["analytics"], prefix="/api/v1/analytics")
