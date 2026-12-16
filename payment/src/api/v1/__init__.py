from fastapi import APIRouter

from .payment.routers import router as payment_router

router = APIRouter()
router.include_router(
    payment_router,
    tags=["payment"],
    prefix="/payments",
)
