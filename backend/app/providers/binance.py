from datetime import datetime, timezone, timedelta
from typing import List, Optional
import httpx
from app.core.config import settings
from app.core.logging import logger
from app.providers.base import MarketDataProvider, MarketBar, AssetQuote, AssetSearchResult
from app.providers.sandbox import SandboxProvider


class BinanceProvider(MarketDataProvider):
    """
    Binance REST Public Market Data Provider for Cryptocurrencies.
    Provides live 24/7 crypto price quotes and historical k-lines.
    """

    def __init__(self):
        self.base_url = settings.BINANCE_API_BASE_URL.rstrip("/")
        self.fallback = SandboxProvider()

    def _normalize_symbol(self, symbol: str) -> str:
        s = symbol.upper().replace("-USD", "").replace("/USD", "").replace("USD", "")
        return f"{s}USDT"

    async def get_asset_quote(self, symbol: str, asset_type: str = "crypto") -> AssetQuote:
        binance_sym = self._normalize_symbol(symbol)
        clean_sym = symbol.upper().replace("-USD", "").replace("/USD", "")
        url = f"{self.base_url}/api/v3/ticker/24hr?symbol={binance_sym}"

        try:
            async with httpx.AsyncClient(timeout=6.0) as client:
                resp = await client.get(url)
                if resp.status_code == 200:
                    d = resp.json()
                    price = float(d.get("lastPrice", 0.0))
                    change = float(d.get("priceChange", 0.0))
                    change_pct = float(d.get("priceChangePercent", 0.0))
                    vol = float(d.get("volume", 0.0))
                    high = float(d.get("highPrice", 0.0))
                    low = float(d.get("lowPrice", 0.0))
                    return AssetQuote(
                        symbol=clean_sym,
                        price=round(price, 2) if price >= 1.0 else round(price, 4),
                        change_24h=round(change, 4),
                        change_24h_percent=round(change_pct, 2),
                        volume_24h=round(vol, 2),
                        high_24h=round(high, 2),
                        low_24h=round(low, 2),
                        timestamp=datetime.now(timezone.utc),
                        currency="USD",
                        provider="binance",
                        is_stale=False,
                    )
        except Exception as e:
            logger.warning("binance_quote_failed", symbol=clean_sym, error=str(e))

        return await self.fallback.get_asset_quote(clean_sym, "crypto")

    async def get_historical_bars(
        self,
        symbol: str,
        asset_type: str = "crypto",
        start: Optional[datetime] = None,
        end: Optional[datetime] = None,
        interval: str = "1d",
    ) -> List[MarketBar]:
        binance_sym = self._normalize_symbol(symbol)
        clean_sym = symbol.upper().replace("-USD", "").replace("/USD", "")
        
        # Map interval
        binance_interval = "1d"
        if interval in ("1h", "4h", "1w", "1m"):
            binance_interval = interval

        url = f"{self.base_url}/api/v3/klines?symbol={binance_sym}&interval={binance_interval}&limit=500"
        if start:
            start_ms = int(start.timestamp() * 1000)
            url += f"&startTime={start_ms}"
        if end:
            end_ms = int(end.timestamp() * 1000)
            url += f"&endTime={end_ms}"

        try:
            async with httpx.AsyncClient(timeout=8.0) as client:
                resp = await client.get(url)
                if resp.status_code == 200:
                    raw_bars = resp.json()
                    results: List[MarketBar] = []
                    for b in raw_bars:
                        # [Open time, Open, High, Low, Close, Volume, Close time, ...]
                        open_time = datetime.fromtimestamp(b[0] / 1000.0, tz=timezone.utc)
                        results.append(MarketBar(
                            symbol=clean_sym,
                            asset_type="crypto",
                            exchange="BINANCE",
                            currency="USD",
                            timestamp=open_time,
                            open=float(b[1]),
                            high=float(b[2]),
                            low=float(b[3]),
                            close=float(b[4]),
                            volume=float(b[5]),
                            provider="binance",
                        ))
                    if results:
                        return results
        except Exception as e:
            logger.warning("binance_klines_failed", symbol=clean_sym, error=str(e))

        return await self.fallback.get_historical_bars(clean_sym, "crypto", start, end, interval)

    async def search_assets(self, query: str) -> List[AssetSearchResult]:
        return await self.fallback.search_assets(query)

    async def get_market_status(self) -> dict:
        return {
            "status": "healthy",
            "provider": "binance",
            "equity_market_open": False,
            "crypto_market_open": True,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

    async def health_check(self) -> bool:
        try:
            async with httpx.AsyncClient(timeout=4.0) as client:
                resp = await client.get(f"{self.base_url}/api/v3/ping")
                return resp.status_code == 200
        except Exception:
            return False
