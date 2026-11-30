from typing import List, Optional
from pydantic_settings import BaseSettings, SettingsConfigDict

_DEFAULT_SECRET = "quantfolio-super-secret-key-for-development-only"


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
    SECRET_KEY: str = _DEFAULT_SECRET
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

    REDIS_URL: str = "redis://localhost:6379/0"
    CELERY_BROKER_URL: str = "redis://localhost:6379/1"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/2"
    CELERY_TASK_ALWAYS_EAGER: bool = False

    RESEND_API_KEY: Optional[str] = None
    EMAIL_FROM: str = "Quantfolio <noreply@localhost>"
    SMTP_HOST: Optional[str] = None
    SMTP_PORT: int = 587
    SMTP_USER: Optional[str] = None
    SMTP_PASSWORD: Optional[str] = None
    SMTP_USE_TLS: bool = True
    APP_PUBLIC_URL: str = "http://localhost:3000"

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
    ALLOW_DEMO_PORTFOLIO_SEED: bool = False

    SENTRY_DSN: Optional[str] = None
    PROMETHEUS_METRICS_ENABLED: bool = True

    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT.lower() == "production"

    @property
    def email_configured(self) -> bool:
        if self.RESEND_API_KEY:
            return True
        return bool(self.SMTP_HOST and self.SMTP_USER and self.SMTP_PASSWORD)

    def assert_secure_startup(self) -> None:
        if not self.is_production:
            return
        key = (self.SECRET_KEY or "").strip()
        if key == _DEFAULT_SECRET or len(key) < 32:
            raise RuntimeError(
                "SECRET_KEY must be set to a unique value of at least 32 characters when ENVIRONMENT=production."
            )


settings = Settings()
