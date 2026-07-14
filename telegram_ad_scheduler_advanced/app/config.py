from pydantic_settings import BaseSettings
from pydantic import Field, field_validator
from typing import List, Optional
import logging

class Settings(BaseSettings):
    # Application Config
    APP_ENV: str = "production"
    APP_SECRET_KEY: str
    WEB_BASE_URL: str = "http://localhost"
    LOG_LEVEL: str = "INFO"

    # Encryption and Security
    TELEGRAM_SESSION_ENCRYPTION_KEY: str
    JWT_SECRET: str
    ADMIN_MANDATORY_2FA: bool = True
    SESSION_EXPIRY_SECONDS: int = 14400

    # Databases
    DATABASE_URL: str
    REDIS_URL: str

    # Telegram Bot
    BOT_TOKEN: str

    # Integrations
    SENTRY_DSN: Optional[str] = None
    STRIPE_SECRET_KEY: Optional[str] = None
    STRIPE_WEBHOOK_SECRET: Optional[str] = None
    RAZORPAY_KEY_ID: Optional[str] = None
    RAZORPAY_KEY_SECRET: Optional[str] = None
    RAZORPAY_WEBHOOK_SECRET: Optional[str] = None

    # SaaS limits
    MIN_CAMPAIGN_INTERVAL_SECONDS: int = 900
    MAX_ACCOUNTS_PER_USER_FREE: int = 1
    MAX_ACCOUNTS_PER_USER_PREMIUM: int = 5
    DAILY_ACCOUNT_SEND_LIMIT: int = 150
    MAX_MEDIA_STORAGE_MB: int = 100
    TRIAL_DURATION_DAYS: int = 7

    # CORS settings
    CORS_ORIGINS: str = "*"

    @property
    def cors_origins_list(self) -> List[str]:
        if self.CORS_ORIGINS == "*":
            return ["*"]
        return [o.strip() for o in self.CORS_ORIGINS.split(",")]

    @field_validator("TELEGRAM_SESSION_ENCRYPTION_KEY")
    @classmethod
    def validate_fernet_key(cls, v: str) -> str:
        if len(v) < 32:
            raise ValueError("TELEGRAM_SESSION_ENCRYPTION_KEY must be a valid cryptography 32-byte key.")
        return v

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"

settings = Settings()
