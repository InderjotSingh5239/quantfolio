import time
import uuid
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
from prometheus_client import generate_latest, CONTENT_TYPE_LATEST

from app.core.config import settings
from app.core.logging import setup_logging, logger
from app.core.telemetry import init_sentry, REQUEST_COUNT, REQUEST_LATENCY
from app.core.database import init_db, async_engine
from app.api.v1 import api_v1_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    setup_logging()
    init_sentry()
    logger.info("quantfolio_starting", environment=settings.ENVIRONMENT, version=settings.APP_VERSION)
    if not settings.RESEND_API_KEY and not (settings.SMTP_HOST and settings.SMTP_USER and settings.SMTP_PASSWORD):
        logger.warning(
            "email_delivery_unconfigured",
            detail="Set RESEND_API_KEY or SMTP_* env vars. Verification codes will be written to logs in this environment.",
        )
    await init_db()
    from app.workers.scheduler import start_scheduler
    start_scheduler()
    yield
    # Shutdown
    logger.info("quantfolio_shutting_down")
    await async_engine.dispose()


app = FastAPI(
    title="Quantfolio API",
    description="Professional Stock & Cryptocurrency Portfolio Intelligence Platform API",
    version=settings.APP_VERSION,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan,
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Structured Request Logging & Prometheus Metrics Middleware
@app.middleware("http")
async def telemetry_middleware(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
    request.state.request_id = request_id
    start_time = time.perf_counter()

    try:
        response = await call_next(request)
        duration = time.perf_counter() - start_time
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Process-Time"] = f"{duration:.4f}s"

        endpoint = request.url.path
        REQUEST_COUNT.labels(method=request.method, endpoint=endpoint, status_code=response.status_code).inc()
        REQUEST_LATENCY.labels(endpoint=endpoint).observe(duration)

        logger.info(
            "request_completed",
            method=request.method,
            path=request.url.path,
            status_code=response.status_code,
            duration_ms=round(duration * 1000, 2),
            request_id=request_id,
        )
        return response
    except Exception as exc:
        duration = time.perf_counter() - start_time
        logger.error(
            "unhandled_server_exception",
            method=request.method,
            path=request.url.path,
            error=str(exc),
            duration_ms=round(duration * 1000, 2),
            request_id=request_id,
        )
        REQUEST_COUNT.labels(method=request.method, endpoint=request.url.path, status_code=500).inc()
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "error": {
                    "code": "INTERNAL_SERVER_ERROR",
                    "message": "An unexpected error occurred while processing your request. Please try again later.",
                },
                "request_id": request_id,
            },
            headers={"X-Request-ID": request_id},
        )


# Global Exception Handlers
@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    request_id = getattr(request.state, "request_id", str(uuid.uuid4()))
    if isinstance(exc.detail, dict):
        code = exc.detail.get("code", f"HTTP_{exc.status_code}")
        message = exc.detail.get("message", "Request failed")
    else:
        code = f"HTTP_{exc.status_code}"
        message = str(exc.detail)
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": {
                "code": code,
                "message": message,
            },
            "request_id": request_id,
        },
        headers={"X-Request-ID": request_id},
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    request_id = getattr(request.state, "request_id", str(uuid.uuid4()))
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "error": {
                "code": "VALIDATION_ERROR",
                "message": "Invalid request parameters or payload.",
                "details": exc.errors(),
            },
            "request_id": request_id,
        },
        headers={"X-Request-ID": request_id},
    )


# Health & Operational Endpoints
@app.get("/health", tags=["Operational"])
async def health_check():
    """Application liveness check."""
    return {
        "status": "healthy",
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "environment": settings.ENVIRONMENT,
    }


@app.get("/ready", tags=["Operational"])
async def readiness_check():
    """Application readiness probe verifying DB connectivity."""
    db_status = "healthy"
    try:
        from sqlalchemy import text
        async with async_engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
    except Exception as e:
        logger.warning("db_readiness_check_failed", error=str(e))
        db_status = "unreachable"

    overall = "healthy" if db_status == "healthy" else "degraded"
    return {
        "status": overall,
        "database": db_status,
        "version": settings.APP_VERSION,
    }


@app.get("/metrics", tags=["Operational"])
async def prometheus_metrics():
    """Prometheus telemetry scrape endpoint."""
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)


# Mount API v1 Routes
app.include_router(api_v1_router, prefix=settings.API_V1_PREFIX)
