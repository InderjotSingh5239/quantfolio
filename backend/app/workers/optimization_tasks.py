import asyncio
from datetime import datetime, timezone
from app.workers.celery_app import celery_app
from app.core.database import AsyncSessionLocal
from app.models.job import Job, JobStatus
from app.services.optimization_service import optimization_service
from sqlalchemy import select


def run_async(coro):
    """Run an async coroutine inside Celery worker or eager test context."""
    import concurrent.futures
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = None

    if loop and loop.is_running():
        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
            return executor.submit(asyncio.run, coro).result()
    else:
        return asyncio.run(coro)


@celery_app.task(bind=True, max_retries=3, default_retry_delay=5)
def run_optimization_task(
    self,
    job_id: str,
    user_id: str,
    portfolio_id: str = None,
    symbols: list = None,
    method: str = "max_sharpe",
    target_return: float = None,
    min_weight: float = 0.0,
    max_weight: float = 1.0,
    lookback_days: int = 252,
):
    async def _execute():
        async with AsyncSessionLocal() as session:
            job_res = await session.execute(select(Job).where(Job.id == job_id))
            job = job_res.scalar_one_or_none()
            if not job:
                return

            try:
                job.status = JobStatus.RUNNING
                job.progress = 20
                job.started_at = datetime.now(timezone.utc)
                await session.commit()

                # Run optimization
                result = await optimization_service.optimize(
                    db=session,
                    user_id=user_id,
                    portfolio_id=portfolio_id,
                    symbols=symbols,
                    method=method,
                    target_return=target_return,
                    min_weight=min_weight,
                    max_weight=max_weight,
                    lookback_days=lookback_days,
                )

                job.status = JobStatus.COMPLETED
                job.progress = 100
                job.result = result
                job.completed_at = datetime.now(timezone.utc)
                await session.commit()
            except Exception as e:
                job.status = JobStatus.FAILED
                job.error_message = str(e)
                job.completed_at = datetime.now(timezone.utc)
                await session.commit()
                raise

    return run_async(_execute())
