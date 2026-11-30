import asyncio
from app.workers.celery_app import celery_app
from app.core.database import AsyncSessionLocal
from app.services.market_data_service import market_data_service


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
def refresh_market_data_task(symbols: list, asset_type: str = "stock"):
    async def _execute():
        async with AsyncSessionLocal() as session:
            for s in symbols:
                await market_data_service.get_historical_bars(
                    db=session,
                    symbol=s,
                    asset_type=asset_type,
                    force_refresh=True,
                )

    return run_async(_execute())
