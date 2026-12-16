import random
import time
from functools import lru_cache
from uuid import UUID, uuid4

import structlog
from fastapi import FastAPI, Header, HTTPException, status

from core.config import settings
from core.logging import configure_logging

configure_logging(level=settings.LOG_LEVEL, json_logs=settings.LOG_JSON)
logger = structlog.get_logger("mock_provider")

app = FastAPI()


@app.post("/process-payment")
def process_payment(idempotency_key: UUID | None = Header(default=None)):
    return _process_payment(idempotency_key or uuid4())


# В моке храним успешные ответы в памяти. Ошибки не кэшируются.
@lru_cache(maxsize=10_000)
def _process_payment(payment_id: UUID):
    errors = [504, 500]
    if random.random() < 0.10:
        if random.choice(errors) == 504:
            logger.warning("mock.simulated_timeout", sleep_sec=10, status_code=504)
            time.sleep(10)
            raise HTTPException(
                status_code=status.HTTP_504_GATEWAY_TIMEOUT, detail="timeout"
            )
        logger.warning("mock.simulated_error", status_code=500)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Bad gateway"
        )

    logger.info("mock.success", payment_id=str(payment_id))
    return {"status": "success"}
