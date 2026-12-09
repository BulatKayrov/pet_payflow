import requests


for i in range(100):
    data = {
        "amount": 100.50,
        "currency": "string",
        "status": "PENDING",
        "description": "string",
        "idempotency_key": f"{i}",
    }
    _ = requests.post(url="http://localhost:5555/v1/payment", json=data)
