from datetime import datetime
from typing import Optional, Dict, Any
from pydantic import BaseModel
from app.models.asset import AssetType


class AssetResponse(BaseModel):
    id: str
    symbol: str
    name: str
    asset_type: AssetType
    exchange: str
    currency: str
    metadata_json: Optional[Dict[str, Any]] = None


class AssetQuoteResponse(BaseModel):
    symbol: str
    price: float
    change_24h: float
    change_24h_percent: float
    volume_24h: float
    high_24h: float
    low_24h: float
    timestamp: datetime
    currency: str
    provider: str
    is_stale: bool
    source: str = "live"


class AssetSearchItem(BaseModel):
    symbol: str
    name: str
    asset_type: str
    exchange: str
    currency: str
    provider: str
