from typing import List, Optional
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    APP_NAME: str = "Quantfolio"
    APP_VERSION: str = "1.0.0"
    ENVIRONMENT: str = "development"
    DEBUG: bool = False
    LOG_LEVEL: str = "INFO"
    SECRET_KEY: str = "quantfolio-super-secret-key-for-development-only"
    API_V1_PREFIX: str = "/api/v1"

    ALLOWED_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000"

    @property
    def cors_origins(self) -> List[str]:
        return [origin.strip() for origin in self.ALLOWED_ORIGINS.split(",") if origin.strip()]

    DATABASE_URL: str = "sqlite+aiosqlite:///./quantfolio.db"
    ASYNC_DATABASE_URL: Optional[str] = None
    SYNC_DATABASE_URL: Optional[str] = None

    @property
    def async_db_url(self) -> str:
        if self.ASYNC_DATABASE_URL:
            return self.ASYNC_DATABASE_URL
        url = self.DATABASE_URL
        if url.startswith("postgres://"):
            return url.replace("postgres://", "postgresql+asyncpg://", 1)
        if url.startswith("postgresql://") and not url.startswith("postgresql+"):
            return url.replace("postgresql://", "postgresql+asyncpg://", 1)
        return url

    @property
    def sync_db_url(self) -> str:
        if self.SYNC_DATABASE_URL:
            return self.SYNC_DATABASE_URL
        url = self.DATABASE_URL
        if url.startswith("postgres://"):
            return url.replace("postgres://", "postgresql+psycopg2://", 1)
        if url.startswith("postgresql://") and not url.startswith("postgresql+"):
            return url.replace("postgresql://", "postgresql+psycopg2://", 1)
        if url.startswith("postgresql+asyncpg://"):
            return url.replace("postgresql+asyncpg://", "postgresql+psycopg2://", 1)
        if url.startswith("sqlite+aiosqlite:///"):
            return url.replace("sqlite+aiosqlite:///", "sqlite:///")
        return url

    # Email (Resend preferred; SMTP fallback). Missing keys warn at startup, do not crash.
    RESEND_API_KEY: Optional[str] = None
    EMAIL_FROM: str = "Quantfolio <noreply@localhost>"
    SMTP_HOST: Optional[str] = None
    SMTP_PORT: int = 587
    SMTP_USER: Optional[str] = None
    SMTP_PASSWORD: Optional[str] = None
    SMTP_USE_TLS: bool = True
    APP_PUBLIC_URL: str = "http://localhost:3000"

    # Market Data
    ALPACA_API_KEY: Optional[str] = None
    ALPACA_SECRET_KEY: Optional[str] = None
    ALPACA_API_BASE_URL: str = "https://data.alpaca.markets/v2"
    ALPACA_BROKER_BASE_URL: str = "https://paper-api.alpaca.markets"

    BINANCE_API_KEY: Optional[str] = None
    BINANCE_SECRET_KEY: Optional[str] = None
    BINANCE_API_BASE_URL: str = "https://api.binance.com"

    COINGECKO_API_BASE_URL: str = "https://api.coingecko.com/api/v3"

    DEFAULT_RISK_FREE_RATE: float = 0.045
    DATA_STALENESS_THRESHOLD_MINUTES: int = 15
    MAX_HISTORICAL_DAYS: int = 1825

    INTERNAL_CRON_TOKEN: Optional[str] = None

    SENTRY_DSN: Optional[str] = None
    PROMETHEUS_METRICS_ENABLED: bool = True


settings = Settings()
