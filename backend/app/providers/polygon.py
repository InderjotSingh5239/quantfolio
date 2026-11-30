from datetime import datetime, timezone, timedelta
from typing import List, Optional
import httpx
from app.core.config import settings
from app.core.logging import logger
from app.providers.base import MarketDataProvider, MarketBar, AssetQuote, AssetSearchResult
from app.providers.sandbox import SandboxProvider


class PolygonProvider(MarketDataProvider):
    """
    Polygon.io Market Data Provider.
    """

    def __init__(self):
        self.api_key = settings.POLYGON_API_KEY
        self.base_url = "https://api.polygon.io"
        self.fallback = SandboxProvider()

    @property
    def is_configured(self) -> bool:
        return bool(self.api_key)

    async def get_asset_quote(self, symbol: str, asset_type: str = "stock") -> AssetQuote:
        if not self.is_configured:
            return await self.fallback.get_asset_quote(symbol, asset_type)

        sym = symbol.upper()
        url = f"{self.base_url}/v2/aggs/ticker/{sym}/prev?apiKey={self.api_key}"
        try:
            async with httpx.AsyncClient(timeout=8.0) as client:
                resp = await client.get(url)
                if resp.status_code == 200:
                    d = resp.json()
                    results = d.get("results", [])
                    if results:
                        bar = results[0]
                        price = float(bar.get("c", 0.0))
                        open_p = float(bar.get("o", 0.0))
                        return AssetQuote(
                            symbol=sym,
                            price=round(price, 2),
                            change_24h=round(price - open_p, 2),
                            change_24h_percent=round(((price - open_p) / open_p) * 100, 2) if open_p else 0.0,
                            volume_24h=float(bar.get("v", 0.0)),
                            high_24h=float(bar.get("h", 0.0)),
                            low_24h=float(bar.get("l", 0.0)),
                            timestamp=datetime.now(timezone.utc),
                            currency="USD",
                            provider="polygon",
                            is_stale=False,
                        )
        except Exception as e:
            logger.warning("polygon_quote_failed", symbol=sym, error=str(e))

        return await self.fallback.get_asset_quote(symbol, asset_type)

    async def get_historical_bars(
        self,
        symbol: str,
        asset_type: str = "stock",
        start: Optional[datetime] = None,
        end: Optional[datetime] = None,
        interval: str = "1d",
    ) -> List[MarketBar]:
        if not self.is_configured:
            return await self.fallback.get_historical_bars(symbol, asset_type, start, end, interval)

        sym = symbol.upper()
        if end is None:
            end = datetime.now(timezone.utc)
        if start is None:
            start = end - timedelta(days=365)

        start_str = start.strftime("%Y-%m-%d")
        end_str = end.strftime("%Y-%m-%d")
        url = f"{self.base_url}/v2/aggs/ticker/{sym}/range/1/day/{start_str}/{end_str}?apiKey={self.api_key}&limit=1000"

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.get(url)
                if resp.status_code == 200:
                    data = resp.json()
                    results = data.get("results", [])
                    bars: List[MarketBar] = []
                    for b in results:
                        ts = datetime.fromtimestamp(b["t"] / 1000.0, tz=timezone.utc)
                        bars.append(MarketBar(
                            symbol=sym,
                            asset_type=asset_type,
                            exchange="POLYGON",
                            currency="USD",
                            timestamp=ts,
                            open=float(b["o"]),
                            high=float(b["h"]),
                            low=float(b["l"]),
                            close=float(b["c"]),
                            volume=float(b["v"]),
                            provider="polygon",
                        ))
                    if bars:
                        return bars
        except Exception as e:
            logger.warning("polygon_bars_failed", symbol=sym, error=str(e))

        return await self.fallback.get_historical_bars(symbol, asset_type, start, end, interval)

    async def search_assets(self, query: str) -> List[AssetSearchResult]:
        return await self.fallback.search_assets(query)

    async def get_market_status(self) -> dict:
        return await self.fallback.get_market_status()

    async def health_check(self) -> bool:
        return True
