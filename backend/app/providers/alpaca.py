from datetime import datetime, timezone, timedelta
from typing import List, Optional
import httpx
from app.core.config import settings
from app.core.logging import logger
from app.providers.base import MarketDataProvider, MarketBar, AssetQuote, AssetSearchResult
from app.providers.exceptions import MarketDataUnavailable


class AlpacaProvider(MarketDataProvider):
    """Alpaca Market Data v2 for equities/ETFs. Fail closed when unconfigured or the API errors."""

    def __init__(self):
        self.api_key = settings.ALPACA_API_KEY
        self.api_secret = settings.ALPACA_SECRET_KEY
        self.base_url = settings.ALPACA_API_BASE_URL.rstrip("/")
        self.broker_url = settings.ALPACA_BROKER_BASE_URL.rstrip("/")
        self._asset_cache: Optional[List[dict]] = None
        self._asset_cache_at: Optional[datetime] = None

    def _get_headers(self) -> dict:
        if not self.api_key or not self.api_secret:
            return {}
        return {
            "APCA-API-KEY-ID": self.api_key,
            "APCA-API-SECRET-KEY": self.api_secret,
        }

    @property
    def is_configured(self) -> bool:
        return bool(self.api_key and self.api_secret)

    def _require_configured(self) -> None:
        if not self.is_configured:
            raise MarketDataUnavailable(
                "Alpaca API keys are not configured. Stock quotes cannot be served.",
                provider="alpaca",
            )

    async def get_asset_quote(self, symbol: str, asset_type: str = "stock") -> AssetQuote:
        self._require_configured()
        sym = symbol.upper()
        if asset_type.lower() == "crypto":
            url = f"{self.base_url}/crypto/latest/quotes?symbols={sym}/USD"
        else:
            url = f"{self.base_url}/stocks/{sym}/quotes/latest"

        try:
            async with httpx.AsyncClient(timeout=8.0) as client:
                resp = await client.get(url, headers=self._get_headers())
                if resp.status_code == 200:
                    data = resp.json()
                    now = datetime.now(timezone.utc)
                    if asset_type.lower() == "crypto":
                        q = data.get("quotes", {}).get(f"{sym}/USD", {})
                    else:
                        q = data.get("quote", {})
                    ap = float(q.get("ap", 0.0) or 0.0)
                    bp = float(q.get("bp", 0.0) or 0.0)
                    price = (ap + bp) / 2.0 if (ap and bp) else ap or bp or 0.0
                    if price > 0:
                        return AssetQuote(
                            symbol=sym,
                            price=round(price, 2),
                            change_24h=0.0,
                            change_24h_percent=0.0,
                            volume_24h=0.0,
                            high_24h=0.0,
                            low_24h=0.0,
                            timestamp=now,
                            currency="USD",
                            provider="alpaca",
                            is_stale=False,
                            source="live",
                        )
                if resp.status_code == 429:
                    logger.warning("alpaca_rate_limited", symbol=sym)
                    raise MarketDataUnavailable("Alpaca rate limit exceeded.", provider="alpaca")
                raise MarketDataUnavailable(
                    f"Alpaca quote failed for {sym} (HTTP {resp.status_code}).",
                    provider="alpaca",
                )
        except MarketDataUnavailable:
            raise
        except Exception as e:
            logger.warning("alpaca_quote_failed", symbol=sym, error=str(e))
            raise MarketDataUnavailable(f"Alpaca quote request failed for {sym}.", provider="alpaca") from e

    async def get_historical_bars(
        self,
        symbol: str,
        asset_type: str = "stock",
        start: Optional[datetime] = None,
        end: Optional[datetime] = None,
        interval: str = "1d",
    ) -> List[MarketBar]:
        self._require_configured()
        sym = symbol.upper()
        if end is None:
            end = datetime.now(timezone.utc)
        if start is None:
            start = end - timedelta(days=365)

        start_str = start.strftime("%Y-%m-%d")
        end_str = end.strftime("%Y-%m-%d")
        tf = "1Day" if interval in ("1d", "1Day") else interval

        if asset_type.lower() == "crypto":
            url = f"{self.base_url}/crypto/bars?symbols={sym}/USD&timeframe={tf}&start={start_str}&end={end_str}&limit=1000"
        else:
            url = f"{self.base_url}/stocks/{sym}/bars?timeframe={tf}&start={start_str}&end={end_str}&limit=1000"

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.get(url, headers=self._get_headers())
                if resp.status_code != 200:
                    raise MarketDataUnavailable(
                        f"Alpaca bars failed for {sym} (HTTP {resp.status_code}).",
                        provider="alpaca",
                    )
                data = resp.json()
                bars_data = data.get("bars", {})
                if isinstance(bars_data, dict):
                    bars_data = bars_data.get(f"{sym}/USD" if asset_type.lower() == "crypto" else sym, [])
                if not bars_data:
                    raise MarketDataUnavailable(f"No Alpaca bars for {sym}.", provider="alpaca")
                result: List[MarketBar] = []
                for b in bars_data:
                    ts = datetime.fromisoformat(b["t"].replace("Z", "+00:00"))
                    result.append(
                        MarketBar(
                            symbol=sym,
                            asset_type=asset_type,
                            exchange="CRYPTO" if asset_type.lower() == "crypto" else "US_EQUITY",
                            currency="USD",
                            timestamp=ts,
                            open=float(b["o"]),
                            high=float(b["h"]),
                            low=float(b["l"]),
                            close=float(b["c"]),
                            volume=float(b["v"]),
                            provider="alpaca",
                        )
                    )
                return result
        except MarketDataUnavailable:
            raise
        except Exception as e:
            logger.warning("alpaca_bars_failed", symbol=sym, error=str(e))
            raise MarketDataUnavailable(f"Alpaca bars request failed for {sym}.", provider="alpaca") from e

    async def search_assets(self, query: str) -> List[AssetSearchResult]:
        self._require_configured()
        q = query.strip().upper()
        now = datetime.now(timezone.utc)
        if self._asset_cache is None or not self._asset_cache_at or (now - self._asset_cache_at).total_seconds() > 600:
            try:
                async with httpx.AsyncClient(timeout=15.0) as client:
                    resp = await client.get(
                        f"{self.broker_url}/v2/assets",
                        headers=self._get_headers(),
                        params={"status": "active", "asset_class": "us_equity"},
                    )
                    if resp.status_code != 200:
                        raise MarketDataUnavailable(
                            f"Alpaca asset search failed (HTTP {resp.status_code}).",
                            provider="alpaca",
                        )
                    self._asset_cache = resp.json()
                    self._asset_cache_at = now
            except MarketDataUnavailable:
                raise
            except Exception as e:
                raise MarketDataUnavailable("Alpaca asset search request failed.", provider="alpaca") from e

        results: List[AssetSearchResult] = []
        for a in self._asset_cache or []:
            symbol = str(a.get("symbol", ""))
            name = str(a.get("name", ""))
            if q in symbol.upper() or q in name.upper():
                cls = str(a.get("class") or a.get("asset_class") or "us_equity")
                atype = "etf" if "etf" in name.lower() or cls == "us_equity" and "ETF" in name else "stock"
                results.append(
                    AssetSearchResult(
                        symbol=symbol,
                        name=name or symbol,
                        asset_type=atype,
                        exchange=str(a.get("exchange") or "US_EQUITY"),
                        currency="USD",
                        provider="alpaca",
                    )
                )
            if len(results) >= 15:
                break
        return results

    async def get_market_status(self) -> dict:
        if not self.is_configured:
            return {
                "status": "degraded",
                "provider": "alpaca",
                "equity_market_open": False,
                "crypto_market_open": True,
                "error": "Alpaca API keys are not configured.",
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                resp = await client.get(f"{self.broker_url}/v2/clock", headers=self._get_headers())
                if resp.status_code == 200:
                    data = resp.json()
                    return {
                        "status": "healthy",
                        "provider": "alpaca",
                        "equity_market_open": data.get("is_open", False),
                        "crypto_market_open": True,
                        "next_open": data.get("next_open"),
                        "next_close": data.get("next_close"),
                        "timestamp": datetime.now(timezone.utc).isoformat(),
                    }
        except Exception as e:
            logger.warning("alpaca_clock_failed", error=str(e))
        return {
            "status": "degraded",
            "provider": "alpaca",
            "equity_market_open": False,
            "crypto_market_open": True,
            "error": "Alpaca clock endpoint unavailable.",
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

    async def health_check(self) -> bool:
        if not self.is_configured:
            return False
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                resp = await client.get(f"{self.broker_url}/v2/clock", headers=self._get_headers())
                return resp.status_code == 200
        except Exception:
            return False
