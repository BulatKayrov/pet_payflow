from fastapi import APIRouter

from .payment.routers import router as payment_router
from .health_check.routers import router as health_check

router = APIRouter()
router.include_router(health_check, prefix="/health", tags=["health"])
router.include_router(
    payment_router,
    tags=["payment"],
    prefix="/payment",
)
