from datetime import datetime, timezone, timedelta
from typing import List, Optional, Dict, Any
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import logger
from app.core.telemetry import MARKET_DATA_REQUESTS
from app.models.asset import Asset, AssetType
from app.models.price_bar import PriceBar
from app.providers.base import MarketBar, AssetQuote, AssetSearchResult
from app.providers.alpaca import AlpacaProvider
from app.providers.binance import BinanceProvider
from app.providers.exceptions import MarketDataUnavailable


class MarketDataService:
    def __init__(self):
        self.alpaca = AlpacaProvider()
        self.binance = BinanceProvider()
        self._memory_cache: Dict[str, Dict[str, Any]] = {}

    def _get_provider_for_asset(self, asset_type: str):
        if asset_type.lower() == "crypto":
            return self.binance
        return self.alpaca

    async def get_quote(self, symbol: str, asset_type: str = "stock") -> AssetQuote:
        sym = symbol.upper().strip()
        cache_key = f"quote:{asset_type}:{sym}"
        now = datetime.now(timezone.utc)

        cached = self._memory_cache.get(cache_key)
        if cached and (now - cached["cached_at"]).total_seconds() < 30:
            quote: AssetQuote = cached["data"].model_copy()
            quote.source = "cached"
            quote.is_stale = False
            return quote

        provider = self._get_provider_for_asset(asset_type)
        try:
            quote = await provider.get_asset_quote(sym, asset_type)
            quote.source = "live"
            MARKET_DATA_REQUESTS.labels(provider=quote.provider, status="success").inc()
            self._memory_cache[cache_key] = {"cached_at": now, "data": quote}
            return quote
        except MarketDataUnavailable:
            MARKET_DATA_REQUESTS.labels(provider="failed", status="error").inc()
            raise
        except Exception as e:
            logger.error("market_data_quote_error", symbol=sym, error=str(e))
            MARKET_DATA_REQUESTS.labels(provider="failed", status="error").inc()
            raise MarketDataUnavailable(f"Quote unavailable for {sym}.", provider="unknown") from e

    async def get_historical_bars(
        self,
        db: Optional[AsyncSession],
        symbol: str,
        asset_type: str = "stock",
        start: Optional[datetime] = None,
        end: Optional[datetime] = None,
        interval: str = "1d",
        force_refresh: bool = False,
    ) -> List[MarketBar]:
        sym = symbol.upper().strip()
        if end is None:
            end = datetime.now(timezone.utc)
        if start is None:
            start = end - timedelta(days=365)

        if db is not None and not force_refresh:
            asset_res = await db.execute(select(Asset).where(Asset.symbol == sym))
            asset = asset_res.scalar_one_or_none()
            if asset:
                bars_res = await db.execute(
                    select(PriceBar)
                    .where(
                        and_(
                            PriceBar.asset_id == asset.id,
                            PriceBar.interval == interval,
                            PriceBar.timestamp >= start,
                            PriceBar.timestamp <= end,
                        )
                    )
                    .order_by(PriceBar.timestamp.asc())
                )
                db_bars = bars_res.scalars().all()
                if len(db_bars) >= 20:
                    return [
                        MarketBar(
                            symbol=sym,
                            asset_type=asset_type,
                            exchange=asset.exchange,
                            currency=asset.currency,
                            timestamp=b.timestamp,
                            open=float(b.open),
                            high=float(b.high),
                            low=float(b.low),
                            close=float(b.close),
                            volume=float(b.volume),
                            provider=b.provider,
                        )
                        for b in db_bars
                    ]

        provider = self._get_provider_for_asset(asset_type)
        bars = await provider.get_historical_bars(sym, asset_type, start, end, interval)
        MARKET_DATA_REQUESTS.labels(provider=provider.__class__.__name__, status="success").inc()

        if db is not None and bars:
            try:
                asset_res = await db.execute(select(Asset).where(Asset.symbol == sym))
                asset = asset_res.scalar_one_or_none()
                if not asset:
                    asset = Asset(
                        symbol=sym,
                        name=f"{sym} Position",
                        asset_type=AssetType(asset_type.upper()),
                        exchange="MARKET",
                        currency="USD",
                    )
                    db.add(asset)
                    await db.flush()

                for b in bars:
                    bar_obj = PriceBar(
                        asset_id=asset.id,
                        timestamp=b.timestamp,
                        interval=interval,
                        open=b.open,
                        high=b.high,
                        low=b.low,
                        close=b.close,
                        volume=b.volume,
                        provider=b.provider,
                    )
                    await db.merge(bar_obj)
                await db.commit()
            except Exception as e:
                logger.warning("bars_db_persist_warning", symbol=sym, error=str(e))
                await db.rollback()

        return bars

    async def search_assets(self, query: str) -> List[AssetSearchResult]:
        q = query.strip()
        results: List[AssetSearchResult] = []
        errors: List[str] = []
        try:
            results.extend(await self.alpaca.search_assets(q))
        except MarketDataUnavailable as e:
            errors.append(str(e))
        try:
            results.extend(await self.binance.search_assets(q))
        except MarketDataUnavailable as e:
            errors.append(str(e))
        if results:
            return results
        raise MarketDataUnavailable(
            errors[0] if errors else "No live market-data search providers available.",
            provider="search",
        )

    async def get_market_health(self) -> dict:
        alpaca_status = await self.alpaca.get_market_status()
        binance_status = await self.binance.get_market_status()
        overall = "live"
        if alpaca_status.get("status") != "healthy" and binance_status.get("status") != "healthy":
            overall = "error"
        elif alpaca_status.get("status") != "healthy" or binance_status.get("status") != "healthy":
            overall = "degraded"
        return {
            "source": overall,
            "alpaca": alpaca_status,
            "binance": binance_status,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }


market_data_service = MarketDataService()
