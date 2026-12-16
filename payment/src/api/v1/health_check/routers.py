from fastapi import APIRouter, status
from fastapi.requests import Request
from fastapi.responses import Response

from api.v1.payment.dependencies import async_session

from api.v1.health_check.utils import check_postgres, check_kafka

router = APIRouter()

@router.get("/live")
async def live_check():
    return {"status": "ok"}


@router.get("/ready")
async def ready_check(session: async_session, request: Request, response: Response):
    checks = {
        "postgres": await check_postgres(session),
        "kafka": await check_kafka(request),
    }
    if any(v != "ok" for v in checks.values()):
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return checks
