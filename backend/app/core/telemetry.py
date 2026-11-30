from typing import Optional
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST
from app.core.config import settings
from app.core.logging import logger

# Sentry setup
def init_sentry():
    if settings.SENTRY_DSN:
        try:
            import sentry_sdk
            sentry_sdk.init(
                dsn=settings.SENTRY_DSN,
                environment=settings.ENVIRONMENT,
                traces_sample_rate=1.0 if settings.ENVIRONMENT == "development" else 0.2,
                profiles_sample_rate=0.2,
            )
            logger.info("sentry_telemetry_initialized", environment=settings.ENVIRONMENT)
        except Exception as e:
            logger.warning("sentry_init_failed", error=str(e))


# Prometheus metrics
REQUEST_COUNT = Counter(
    "quantfolio_http_requests_total",
    "Total HTTP requests received",
    ["method", "endpoint", "status_code"],
)

REQUEST_LATENCY = Histogram(
    "quantfolio_http_request_duration_seconds",
    "HTTP request latency in seconds",
    ["endpoint"],
    buckets=[0.01, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0],
)

PORTFOLIO_CALCULATION_TIME = Histogram(
    "quantfolio_calculation_duration_seconds",
    "Time taken to recompute portfolio metrics",
    buckets=[0.05, 0.1, 0.25, 0.5, 1.0, 2.0, 5.0],
)

OPTIMIZATION_JOBS = Counter(
    "quantfolio_optimization_jobs_total",
    "Total portfolio optimization jobs requested",
    ["status"],
)

MONTE_CARLO_JOBS = Counter(
    "quantfolio_monte_carlo_jobs_total",
    "Total Monte Carlo simulation jobs requested",
    ["status"],
)

MARKET_DATA_REQUESTS = Counter(
    "quantfolio_market_data_requests_total",
    "Total market data provider requests",
    ["provider", "status"],
)
