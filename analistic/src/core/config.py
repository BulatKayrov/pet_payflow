from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL

BASE_DIR = Path(__file__).resolve().parent.parent  # src


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BASE_DIR.parent / ".env",
        case_sensitive=False,
    )
    # app
    APP_PORT: int = 8090
    APP_HOST: str = "0.0.0.0"
    APP_WORKERS: int = 1

    # Postgres
    POSTGRES_DB: str = "analistic"
    POSTGRES_USER: str = "admin"
    POSTGRES_PASSWORD: str = "admin"
    POSTGRES_PORT: int = 5432
    POSTGRES_HOST: str = "localhost"
    POOL_SIZE: int = 2
    MAX_OVERFLOW: int = 5
    POOL_TIMEOUT: int = 30
    POOL_RECYCLE: int = 1800
    POOL_PRE_PING: bool = True
    DB_DEBUG: bool = False

    # Redis cache
    REDIS_URL: str = "redis://localhost:6379/0"
    SUMMARY_CACHE_TTL_SECONDS: int = Field(default=60, gt=0)

    @property
    def db_url(self):
        return URL.create(
            drivername="postgresql+asyncpg",
            username=self.POSTGRES_USER,
            password=self.POSTGRES_PASSWORD,
            host=self.POSTGRES_HOST,
            port=self.POSTGRES_PORT,
            database=self.POSTGRES_DB,
        ).render_as_string(hide_password=False)

    # kafka
    BOOTSTRAP_SERVERS: str = "kafka:9092"
    GROUP_ID: str = "payments"
    #
    # # logging
    # LOG_LEVEL: str = "INFO"
    # LOG_JSON: bool = True


settings = Settings()
