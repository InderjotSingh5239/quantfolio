import asyncio
from app.workers.celery_app import celery_app
from app.core.database import AsyncSessionLocal
from app.models.portfolio import Portfolio
from app.services.transaction_service import transaction_service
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


@celery_app.task
def recalculate_portfolio_task(portfolio_id: str):
    async def _execute():
        async with AsyncSessionLocal() as session:
            p_res = await session.execute(select(Portfolio).where(Portfolio.id == portfolio_id))
            portfolio = p_res.scalar_one_or_none()
            if portfolio:
                await transaction_service.refresh_portfolio_holdings_and_snapshot(session, portfolio)
                await session.commit()

    return run_async(_execute())
