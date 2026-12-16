import requests


for i in range(100):
    data = {
        "amount": 100.50,
        "currency": "RUB",
        "description": "string",
        "idempotency_key": f"{i}",
    }
    _ = requests.post(url="http://localhost:5555/api/v1/payments", json=data)
