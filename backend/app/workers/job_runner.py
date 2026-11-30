from datetime import datetime, timezone
from sqlalchemy import select

from app.core.database import AsyncSessionLocal
from app.core.logging import logger
from app.models.job import Job, JobStatus
from app.models.alert import Alert, AlertType
from app.services.optimization_service import optimization_service
from app.services.simulation_service import simulation_service
from app.services.analytics_service import analytics_service


async def execute_optimization_job(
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
            await session.rollback()
            job_res = await session.execute(select(Job).where(Job.id == job_id))
            job = job_res.scalar_one_or_none()
            if job:
                job.status = JobStatus.FAILED
                job.error_message = str(e)
                job.completed_at = datetime.now(timezone.utc)
                await session.commit()
            logger.error("optimization_job_failed", job_id=job_id, error=str(e))


async def execute_simulation_job(
    job_id: str,
    user_id: str,
    portfolio_id: str,
    horizon_days: int = 90,
    num_simulations: int = 5000,
    target_value: float = None,
):
    async with AsyncSessionLocal() as session:
        job_res = await session.execute(select(Job).where(Job.id == job_id))
        job = job_res.scalar_one_or_none()
        if not job:
            return
        try:
            job.status = JobStatus.RUNNING
            job.progress = 25
            job.started_at = datetime.now(timezone.utc)
            await session.commit()
            result = await simulation_service.simulate(
                db=session,
                user_id=user_id,
                portfolio_id=portfolio_id,
                horizon_days=horizon_days,
                num_simulations=num_simulations,
                target_value=target_value,
            )
            job.status = JobStatus.COMPLETED
            job.progress = 100
            job.result = result
            job.completed_at = datetime.now(timezone.utc)
            await session.commit()
        except Exception as e:
            await session.rollback()
            job_res = await session.execute(select(Job).where(Job.id == job_id))
            job = job_res.scalar_one_or_none()
            if job:
                job.status = JobStatus.FAILED
                job.error_message = str(e)
                job.completed_at = datetime.now(timezone.utc)
                await session.commit()
            logger.error("simulation_job_failed", job_id=job_id, error=str(e))


async def evaluate_alerts():
    async with AsyncSessionLocal() as session:
        alerts_res = await session.execute(select(Alert).where(Alert.enabled.is_(True)))
        alerts = alerts_res.scalars().all()
        for alert in alerts:
            try:
                if alert.type == AlertType.MAX_DRAWDOWN:
                    dd_data = await analytics_service.get_drawdown(session, alert.user_id, alert.portfolio_id)
                    if abs(dd_data["current_drawdown"]) >= float(alert.threshold):
                        alert.last_triggered_at = datetime.now(timezone.utc)
                elif alert.type == AlertType.VOLATILITY_SPIKE:
                    risk_data = await analytics_service.get_risk_metrics(session, alert.user_id, alert.portfolio_id)
                    if risk_data["metrics"]["volatility"] >= float(alert.threshold):
                        alert.last_triggered_at = datetime.now(timezone.utc)
            except Exception as e:
                logger.warning("alert_eval_skipped", alert_id=alert.id, error=str(e))
        await session.commit()
