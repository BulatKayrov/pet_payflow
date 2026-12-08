import time

from fastapi import FastAPI, HTTPException
import random

from fastapi import status

app = FastAPI()


@app.post("/process-payment")
def process_payment():
    errors = [504, 500]
    if random.random() < 0.10:
        if random.choice(errors) == 504:
            time.sleep(10)
            raise HTTPException(
                status_code=status.HTTP_504_GATEWAY_TIMEOUT, detail="timeout"
            )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Bad gateway"
        )

    return {"status": "success"}
