import json
from typing import List
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

    APP_ENV: str = "production"
    APP_SECRET: str = "super-secret-random-key-here"

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@db:5432/telegram_scheduler"
    REDIS_URL: str = "redis://redis:6379/0"

    # Bot
    BOT_TOKEN: str = "1234567890:ABCdefGhIJKlmNoPQRstuvWXyz-12345678"

    # Web Dashboard Settings
    WEB_BASE_URL: str = "https://yourdomain.com"
    JWT_SECRET: str = "another-secure-secret-key-for-dashboard"
    AUTH_TOKEN_EXPIRY: int = 86400  # 24 hours
    CORS_ORIGINS: str = '["https://yourdomain.com"]'

    # Security
    TELEGRAM_SESSION_ENCRYPTION_KEY: str

    # Business Constraints / Anti-Spam
    MINIMUM_CAMPAIGN_INTERVAL: int = 900  # 15 mins
    MAXIMUM_DAILY_MESSAGES_PER_ACCOUNT: int = 150
    MAXIMUM_DAILY_MESSAGES_PER_DESTINATION: int = 10
    MEDIA_STORAGE_PATH: str = "/app/media_storage"

    # Monitoring
    SENTRY_DSN: str = ""

    @property
    def cors_origins_list(self) -> List[str]:
        try:
            return json.loads(self.CORS_ORIGINS)
        except Exception:
            return [self.WEB_BASE_URL]


settings = Settings()
