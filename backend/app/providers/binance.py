from datetime import datetime, timezone, timedelta
from typing import List, Optional
import httpx
from app.core.config import settings
from app.core.logging import logger
from app.providers.base import MarketDataProvider, MarketBar, AssetQuote, AssetSearchResult
from app.providers.exceptions import MarketDataUnavailable


class BinanceProvider(MarketDataProvider):
    """
    Binance REST Public Market Data Provider for Cryptocurrencies.
    Provides live 24/7 crypto price quotes and historical k-lines.
    """

    def __init__(self):
        self.base_url = settings.BINANCE_API_BASE_URL.rstrip("/")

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
                        source="live",
                    )
        except Exception as e:
            logger.warning("binance_quote_failed", symbol=clean_sym, error=str(e))

        raise MarketDataUnavailable(f"Binance quote unavailable for {clean_sym}.", provider="binance")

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

        raise MarketDataUnavailable(f"Binance klines unavailable for {clean_sym}.", provider="binance")

    async def search_assets(self, query: str) -> List[AssetSearchResult]:
        q = query.strip().upper().replace("-USD", "").replace("/USD", "").replace("USDT", "")
        if not q:
            return []
        url = f"{settings.COINGECKO_API_BASE_URL.rstrip('/')}/search?query={query.strip()}"
        try:
            async with httpx.AsyncClient(timeout=8.0) as client:
                resp = await client.get(url)
                if resp.status_code != 200:
                    raise MarketDataUnavailable(
                        f"CoinGecko search failed (HTTP {resp.status_code}).",
                        provider="coingecko",
                    )
                coins = resp.json().get("coins") or []
                results: List[AssetSearchResult] = []
                for c in coins[:15]:
                    symbol = str(c.get("symbol", "")).upper()
                    if not symbol:
                        continue
                    results.append(
                        AssetSearchResult(
                            symbol=symbol,
                            name=str(c.get("name") or symbol),
                            asset_type="crypto",
                            exchange="CRYPTO",
                            currency="USD",
                            provider="coingecko",
                        )
                    )
                if results:
                    return results
        except MarketDataUnavailable:
            raise
        except Exception as e:
            logger.warning("coingecko_search_failed", error=str(e))

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.get(f"{self.base_url}/api/v3/exchangeInfo")
                if resp.status_code != 200:
                    raise MarketDataUnavailable("Binance exchangeInfo unavailable.", provider="binance")
                results = []
                for s in resp.json().get("symbols", []):
                    if s.get("status") != "TRADING" or not str(s.get("symbol", "")).endswith("USDT"):
                        continue
                    base = str(s.get("baseAsset", ""))
                    if q in base or q in str(s.get("symbol", "")):
                        results.append(
                            AssetSearchResult(
                                symbol=base,
                                name=base,
                                asset_type="crypto",
                                exchange="BINANCE",
                                currency="USD",
                                provider="binance",
                            )
                        )
                    if len(results) >= 15:
                        break
                return results
        except MarketDataUnavailable:
            raise
        except Exception as e:
            raise MarketDataUnavailable("Crypto asset search failed.", provider="binance") from e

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
