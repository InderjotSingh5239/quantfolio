from celery import Celery
from app.core.config import settings

celery_app = Celery(
    "quantfolio",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=300,  # 5 minutes maximum
    task_always_eager=settings.CELERY_TASK_ALWAYS_EAGER,  # Runs in-process when eager (for local dev/tests)
    worker_prefetch_multiplier=1,
)

# Autodiscover worker tasks
celery_app.autodiscover_tasks([
    "app.workers.optimization_tasks",
    "app.workers.simulation_tasks",
    "app.workers.market_tasks",
    "app.workers.portfolio_tasks",
    "app.workers.alert_tasks",
])
