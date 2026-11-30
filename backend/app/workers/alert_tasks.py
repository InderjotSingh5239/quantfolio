import asyncio
from datetime import datetime, timezone
from app.workers.celery_app import celery_app
from app.core.database import AsyncSessionLocal
from app.models.alert import Alert, AlertType
from app.services.analytics_service import analytics_service
from sqlalchemy import select


def run_async(coro):
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


@celery_app.task
def evaluate_alerts_task():
    async def _execute():
        async with AsyncSessionLocal() as session:
            alerts_res = await session.execute(select(Alert).where(Alert.enabled.is_(True)))
            alerts = alerts_res.scalars().all()
            for alert in alerts:
                try:
                    if alert.type == AlertType.MAX_DRAWDOWN:
                        dd_data = await analytics_service.get_drawdown(session, alert.user_id, alert.portfolio_id)
                        curr_dd = abs(dd_data["current_drawdown"])
                        if curr_dd >= float(alert.threshold):
                            alert.last_triggered_at = datetime.now(timezone.utc)
                    elif alert.type == AlertType.VOLATILITY_SPIKE:
                        risk_data = await analytics_service.get_risk_metrics(session, alert.user_id, alert.portfolio_id)
                        vol = risk_data["metrics"]["volatility"]
                        if vol >= float(alert.threshold):
                            alert.last_triggered_at = datetime.now(timezone.utc)
                except Exception:
                    continue
            await session.commit()

    return run_async(_execute())
