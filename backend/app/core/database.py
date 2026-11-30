from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import DeclarativeBase
from app.core.config import settings
from app.core.logging import logger


class Base(DeclarativeBase):
    pass


# Configure Async Engine
engine_kwargs = {"echo": settings.DEBUG}
if settings.async_db_url.startswith("sqlite"):
    # SQLite-specific concurrency settings
    engine_kwargs["connect_args"] = {"check_same_thread": False}
else:
    engine_kwargs["pool_size"] = 10
    engine_kwargs["max_overflow"] = 20
    engine_kwargs["pool_pre_ping"] = True

async_engine = create_async_engine(settings.async_db_url, **engine_kwargs)

AsyncSessionLocal = async_sessionmaker(
    bind=async_engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Dependency that provides an async database session."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def init_db():
    """Initialize database tables and TimescaleDB extension if applicable."""
    async with async_engine.begin() as conn:
        if not settings.async_db_url.startswith("sqlite"):
            # Try enabling TimescaleDB extension if PostgreSQL
            try:
                from sqlalchemy import text
                await conn.execute(text("CREATE EXTENSION IF NOT EXISTS timescaledb CASCADE;"))
                logger.info("timescaledb_extension_initialized")
            except Exception as e:
                logger.warning("timescaledb_extension_not_available", error=str(e))
        
        # Create all declared tables
        await conn.run_sync(Base.metadata.create_all)
        
        # Enable hypertable for price_bars in PostgreSQL if timescaledb is present
        if not settings.async_db_url.startswith("sqlite"):
            try:
                from sqlalchemy import text
                await conn.execute(text(
                    "SELECT create_hypertable('price_bars', 'timestamp', if_not_exists => TRUE);"
                ))
                logger.info("timescaledb_hypertable_created", table="price_bars")
            except Exception as e:
                logger.info("timescaledb_hypertable_skipped", detail=str(e))
