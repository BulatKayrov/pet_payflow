import os

os.environ.update(
    {
        "POSTGRES_HOST": os.getenv("TEST_POSTGRES_HOST", "localhost"),
        "POSTGRES_PORT": os.getenv("TEST_POSTGRES_PORT", "55432"),
        "POSTGRES_DB": "payment_test",
        "POSTGRES_USER": "test",
        "POSTGRES_PASSWORD": "test",
        "LOG_LEVEL": "WARNING",
    }
)
