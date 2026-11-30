from abc import ABC, abstractmethod
from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field


class MarketBar(BaseModel):
    symbol: str
    asset_type: str  # "stock", "etf", "crypto"
    exchange: str
    currency: str = "USD"
    timestamp: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float
    provider: str


class AssetQuote(BaseModel):
    symbol: str
    price: float
    change_24h: float = 0.0
    change_24h_percent: float = 0.0
    volume_24h: float = 0.0
    high_24h: float = 0.0
    low_24h: float = 0.0
    timestamp: datetime
    currency: str = "USD"
    provider: str
    is_stale: bool = False
    source: str = "live"  # live | cached | sandbox | degraded


class AssetSearchResult(BaseModel):
    symbol: str
    name: str
    asset_type: str
    exchange: str
    currency: str = "USD"
    provider: str


class MarketDataProvider(ABC):
    @abstractmethod
    async def get_asset_quote(self, symbol: str, asset_type: str = "stock") -> AssetQuote:
        """Fetch current real-time or latest available quote for an asset."""
        pass

    @abstractmethod
    async def get_historical_bars(
        self,
        symbol: str,
        asset_type: str = "stock",
        start: Optional[datetime] = None,
        end: Optional[datetime] = None,
        interval: str = "1d",
    ) -> List[MarketBar]:
        """Fetch historical OHLCV bars normalized into internal MarketBar format."""
        pass

    @abstractmethod
    async def search_assets(self, query: str) -> List[AssetSearchResult]:
        """Search assets across supported instruments."""
        pass

    @abstractmethod
    async def get_market_status(self) -> dict:
        """Return provider connection health, market session status and data freshness."""
        pass

    @abstractmethod
    async def health_check(self) -> bool:
        """Ping provider API endpoint to verify connectivity."""
        pass
