"""Application configuration via environment variables."""

from functools import lru_cache
from typing import List, Optional, Tuple

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings loaded from env / .env files."""

    model_config = SettingsConfigDict(
        env_file=(".env", ".env.development"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = Field(default="outdoor-reseller", alias="APP_NAME")
    debug: bool = Field(default=False, alias="DEBUG")
    secret_key: str = Field(default="change-me", alias="SECRET_KEY")
    api_v1_prefix: str = Field(default="/api/v1", alias="API_V1_PREFIX")
    timezone: str = Field(default="Asia/Shanghai", alias="TIMEZONE")

    database_url: str = Field(
        default="postgresql+asyncpg://postgres:postgres@localhost:5432/reseller",
        alias="DATABASE_URL",
    )
    database_url_sync: str = Field(
        default="postgresql+psycopg://postgres:postgres@localhost:5432/reseller",
        alias="DATABASE_URL_SYNC",
    )
    database_pool_size: int = Field(default=10, alias="DATABASE_POOL_SIZE")

    redis_url: str = Field(default="redis://localhost:6379/0", alias="REDIS_URL")
    celery_broker_url: str = Field(
        default="redis://localhost:6379/1", alias="CELERY_BROKER_URL"
    )
    celery_result_backend: str = Field(
        default="redis://localhost:6379/2", alias="CELERY_RESULT_BACKEND"
    )

    crawler_concurrency: int = Field(default=5, alias="CRAWLER_CONCURRENCY")
    crawler_default_interval_minutes: int = Field(
        default=60, alias="CRAWLER_DEFAULT_INTERVAL_MINUTES"
    )
    crawler_use_playwright: bool = Field(default=False, alias="CRAWLER_USE_PLAYWRIGHT")
    proxy_list: str = Field(default="", alias="PROXY_LIST")

    fernet_key: Optional[str] = Field(default=None, alias="FERNET_KEY")

    telegram_bot_token: Optional[str] = Field(default=None, alias="TELEGRAM_BOT_TOKEN")
    telegram_chat_id: Optional[str] = Field(default=None, alias="TELEGRAM_CHAT_ID")

    admin_api_token: Optional[str] = Field(default=None, alias="ADMIN_API_TOKEN")

    default_profit_margin: float = Field(default=0.4, alias="DEFAULT_PROFIT_MARGIN")

    images_dir: str = Field(default="/data/images", alias="IMAGES_DIR")

    cors_origins: str = Field(
        default="",
        alias="CORS_ORIGINS",
        description="Comma-separated allowed browser origins; empty or * means all.",
    )
    expose_openapi: bool = Field(
        default=True,
        alias="EXPOSE_OPENAPI",
        description="If false, disables /docs, /redoc, and /openapi.json.",
    )
    security_headers_enabled: bool = Field(
        default=True,
        alias="SECURITY_HEADERS_ENABLED",
    )

    def get_cors_config(self) -> Tuple[List[str], bool]:
        """Return (allow_origins, allow_credentials). * origin disables credentials."""

        raw = self.cors_origins.strip()
        if not raw or raw == "*":
            return (["*"], False)
        parts = [p.strip() for p in raw.split(",") if p.strip()]
        if not parts:
            return (["*"], False)
        return (parts, True)


@lru_cache
def get_settings() -> Settings:
    """Return cached settings instance."""

    return Settings()

