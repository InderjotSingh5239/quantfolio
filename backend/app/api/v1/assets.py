from typing import List
from datetime import datetime, timezone, timedelta
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db, get_current_user
from app.models.user import User
from app.schemas.common import ApiResponse
from app.schemas.asset import AssetQuoteResponse, AssetSearchItem
from app.providers.exceptions import MarketDataUnavailable
from app.services.market_data_service import market_data_service

router = APIRouter(prefix="/assets", tags=["Market Data & Assets"])


@router.get("/market/status", response_model=ApiResponse[dict])
async def get_market_status(current_user: User = Depends(get_current_user)):
    """Retrieve market status and provider connectivity health."""
    status_data = await market_data_service.get_market_health()
    return ApiResponse(data=status_data)


@router.get("/search", response_model=ApiResponse[List[AssetSearchItem]])
async def search_assets(
    q: str = Query(..., min_length=1, max_length=50, description="Symbol or asset name search term"),
    current_user: User = Depends(get_current_user),
):
    """Global search across stocks, ETFs, and cryptocurrencies."""
    try:
        results = await market_data_service.search_assets(q)
    except MarketDataUnavailable as e:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail={"code": "MARKET_DATA_UNAVAILABLE", "message": e.message},
        ) from e
    return ApiResponse(
        data=[
            AssetSearchItem(
                symbol=r.symbol,
                name=r.name,
                asset_type=r.asset_type,
                exchange=r.exchange,
                currency=r.currency,
                provider=r.provider,
            )
            for r in results
        ]
    )


@router.get("/{symbol}/quote", response_model=ApiResponse[AssetQuoteResponse])
async def get_asset_quote(
    symbol: str,
    asset_type: str = Query(default="stock", description="'stock', 'etf', or 'crypto'"),
    current_user: User = Depends(get_current_user),
):
    """Retrieve latest real-time quote for a specific asset."""
    try:
        quote = await market_data_service.get_quote(symbol, asset_type)
    except MarketDataUnavailable as e:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail={"code": "MARKET_DATA_UNAVAILABLE", "message": e.message},
        ) from e
    return ApiResponse(
        data=AssetQuoteResponse(
            symbol=quote.symbol,
            price=quote.price,
            change_24h=quote.change_24h,
            change_24h_percent=quote.change_24h_percent,
            volume_24h=quote.volume_24h,
            high_24h=quote.high_24h,
            low_24h=quote.low_24h,
            timestamp=quote.timestamp,
            currency=quote.currency,
            provider=quote.provider,
            is_stale=quote.is_stale,
            source=quote.source,
        )
    )


@router.get("/{symbol}/prices", response_model=ApiResponse[List[dict]])
async def get_historical_prices(
    symbol: str,
    asset_type: str = Query(default="stock"),
    days: int = Query(default=365, ge=7, le=1825),
    interval: str = Query(default="1d"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Retrieve normalized historical OHLCV bars for an asset."""
    start_date = datetime.now(timezone.utc) - timedelta(days=days)
    try:
        bars = await market_data_service.get_historical_bars(
            db=db,
            symbol=symbol,
            asset_type=asset_type,
            start=start_date,
            interval=interval,
        )
    except MarketDataUnavailable as e:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail={"code": "MARKET_DATA_UNAVAILABLE", "message": e.message},
        ) from e
    return ApiResponse(
        data=[
            {
                "timestamp": b.timestamp.strftime("%Y-%m-%d"),
                "open": b.open,
                "high": b.high,
                "low": b.low,
                "close": b.close,
                "volume": b.volume,
                "provider": b.provider,
            }
            for b in bars
        ]
    )
