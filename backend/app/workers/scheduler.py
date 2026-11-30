from apscheduler.schedulers.asyncio import AsyncIOScheduler
from app.core.logging import logger
from app.workers.job_runner import evaluate_alerts

_scheduler: AsyncIOScheduler | None = None


def start_scheduler() -> None:
    global _scheduler
    if _scheduler is not None:
        return
    try:
        _scheduler = AsyncIOScheduler(timezone="UTC")
        _scheduler.add_job(evaluate_alerts, "interval", minutes=15, id="evaluate_alerts", replace_existing=True)
        _scheduler.start()
        logger.info("apscheduler_started", jobs=["evaluate_alerts"])
    except Exception as e:
        logger.warning("apscheduler_start_failed", error=str(e))
        _scheduler = None
