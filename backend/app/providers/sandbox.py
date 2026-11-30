from datetime import datetime, timedelta, timezone
from typing import List, Optional
import math
import hashlib
from app.providers.base import MarketDataProvider, MarketBar, AssetQuote, AssetSearchResult

# Known baseline anchor prices and asset metadata
ANCHOR_ASSETS = {
    "AAPL": {"name": "Apple Inc.", "type": "stock", "exchange": "NASDAQ", "base_price": 225.0, "vol": 0.22, "drift": 0.12},
    "MSFT": {"name": "Microsoft Corporation", "type": "stock", "exchange": "NASDAQ", "base_price": 420.0, "vol": 0.20, "drift": 0.14},
    "NVDA": {"name": "NVIDIA Corporation", "type": "stock", "exchange": "NASDAQ", "base_price": 125.0, "vol": 0.45, "drift": 0.35},
    "GOOGL": {"name": "Alphabet Inc.", "type": "stock", "exchange": "NASDAQ", "base_price": 175.0, "vol": 0.24, "drift": 0.15},
    "AMZN": {"name": "Amazon.com Inc.", "type": "stock", "exchange": "NASDAQ", "base_price": 185.0, "vol": 0.26, "drift": 0.16},
    "TSLA": {"name": "Tesla Inc.", "type": "stock", "exchange": "NASDAQ", "base_price": 210.0, "vol": 0.55, "drift": 0.10},
    "SPY": {"name": "SPDR S&P 500 ETF Trust", "type": "etf", "exchange": "NYSE Arca", "base_price": 545.0, "vol": 0.14, "drift": 0.09},
    "QQQ": {"name": "Invesco QQQ Trust", "type": "etf", "exchange": "NASDAQ", "base_price": 475.0, "vol": 0.18, "drift": 0.13},
    "BTC": {"name": "Bitcoin", "type": "crypto", "exchange": "Crypto", "base_price": 62000.0, "vol": 0.58, "drift": 0.25},
    "ETH": {"name": "Ethereum", "type": "crypto", "exchange": "Crypto", "base_price": 2600.0, "vol": 0.65, "drift": 0.22},
    "SOL": {"name": "Solana", "type": "crypto", "exchange": "Crypto", "base_price": 145.0, "vol": 0.85, "drift": 0.30},
}


def _pseudo_random_normal(seed_str: str) -> float:
    """Deterministic pseudo-random normal standard variate using sha256 hash."""
    h = hashlib.sha256(seed_str.encode()).hexdigest()
    # Uniform u1, u2 in (0, 1)
    u1 = (int(h[:8], 16) + 1.0) / (0xFFFFFFFF + 2.0)
    u2 = (int(h[8:16], 16) + 1.0) / (0xFFFFFFFF + 2.0)
    # Box-Muller transform
    z0 = math.sqrt(-2.0 * math.log(u1)) * math.cos(2.0 * math.pi * u2)
    return z0


class SandboxProvider(MarketDataProvider):
    """
    Deterministic Sandbox Market Data Provider.
    Generates realistic, mathematically consistent OHLCV prices and quotes
    using calibrated drift-diffusion processes when live external APIs are unconfigured.
    """

    async def get_asset_quote(self, symbol: str, asset_type: str = "stock") -> AssetQuote:
        sym = symbol.upper().replace("-USD", "").replace("/USD", "")
        meta = ANCHOR_ASSETS.get(sym, {
            "name": f"{sym} Asset",
            "type": asset_type,
            "exchange": "Market",
            "base_price": 100.0,
            "vol": 0.25,
            "drift": 0.08,
        })
        now = datetime.now(timezone.utc)
        # Generate stable latest price with a small intraday perturbation
        seed = f"{sym}-{now.strftime('%Y-%m-%d-%H')}"
        pert = _pseudo_random_normal(seed) * (meta["vol"] / math.sqrt(252)) * 0.5
        price = round(meta["base_price"] * (1.0 + pert), 2)
        change_pct = round(pert * 100, 2)
        change_val = round(price - meta["base_price"], 2)

        return AssetQuote(
            symbol=sym,
            price=max(price, 0.01),
            change_24h=change_val,
            change_24h_percent=change_pct,
            volume_24h=round(1000000.0 * (1.0 + abs(pert) * 2), 2),
            high_24h=round(price * 1.02, 2),
            low_24h=round(price * 0.98, 2),
            timestamp=now,
            currency="USD",
            provider="sandbox",
            is_stale=False,
        )

    async def get_historical_bars(
        self,
        symbol: str,
        asset_type: str = "stock",
        start: Optional[datetime] = None,
        end: Optional[datetime] = None,
        interval: str = "1d",
    ) -> List[MarketBar]:
        sym = symbol.upper().replace("-USD", "").replace("/USD", "")
        meta = ANCHOR_ASSETS.get(sym, {
            "name": f"{sym} Asset",
            "type": asset_type,
            "exchange": "Market",
            "base_price": 100.0,
            "vol": 0.25,
            "drift": 0.08,
        })

        if end is None:
            end = datetime.now(timezone.utc)
        if start is None:
            start = end - timedelta(days=365)

        dt = 1.0 / 252.0 if meta["type"] != "crypto" else 1.0 / 365.0
        drift = meta["drift"]
        vol = meta["vol"]

        # Number of days to simulate backward from start to end
        days = (end.date() - start.date()).days
        if days <= 0:
            days = 30

        # Construct continuous deterministic price series
        bars: List[MarketBar] = []
        current_price = meta["base_price"]

        # Rewind price to start
        total_time = days * dt
        start_price = current_price * math.exp(-drift * total_time)

        price = start_price
        curr_date = start

        for i in range(days + 1):
            date_str = curr_date.strftime("%Y-%m-%d")
            # For stocks/ETFs, skip weekends
            if meta["type"] != "crypto" and curr_date.weekday() >= 5:
                curr_date += timedelta(days=1)
                continue

            z = _pseudo_random_normal(f"{sym}-daily-{date_str}")
            # Geometric Brownian step: S_{t+1} = S_t * exp((mu - 0.5*sigma^2)*dt + sigma*sqrt(dt)*Z)
            ret = math.exp((drift - 0.5 * vol**2) * dt + vol * math.sqrt(dt) * z)
            open_price = price
            close_price = price * ret
            high_price = max(open_price, close_price) * (1.0 + abs(_pseudo_random_normal(f"{sym}-hi-{date_str}")) * 0.008)
            low_price = min(open_price, close_price) * (1.0 - abs(_pseudo_random_normal(f"{sym}-lo-{date_str}")) * 0.008)
            volume = max(round(100000 * (1.0 + abs(z) * 1.5)), 1000)

            bars.append(MarketBar(
                symbol=sym,
                asset_type=meta["type"],
                exchange=meta["exchange"],
                currency="USD",
                timestamp=curr_date,
                open=round(open_price, 4),
                high=round(high_price, 4),
                low=round(low_price, 4),
                close=round(close_price, 4),
                volume=float(volume),
                provider="sandbox",
            ))

            price = close_price
            curr_date += timedelta(days=1)

        return bars

    async def search_assets(self, query: str) -> List[AssetSearchResult]:
        q = query.strip().upper()
        results = []
        for sym, data in ANCHOR_ASSETS.items():
            if q in sym or q in data["name"].upper():
                results.append(AssetSearchResult(
                    symbol=sym,
                    name=data["name"],
                    asset_type=data["type"],
                    exchange=data["exchange"],
                    currency="USD",
                    provider="sandbox",
                ))
        return results

    async def get_market_status(self) -> dict:
        now = datetime.now(timezone.utc)
        # US Equity hours: Mon-Fri 9:30 AM to 4:00 PM Eastern (approx 13:30 to 20:00 UTC)
        is_weekday = now.weekday() < 5
        equity_open = is_weekday and (13 <= now.hour <= 20)
        return {
            "status": "healthy",
            "provider": "sandbox",
            "equity_market_open": equity_open,
            "crypto_market_open": True,
            "timestamp": now.isoformat(),
        }

    async def health_check(self) -> bool:
        return True
