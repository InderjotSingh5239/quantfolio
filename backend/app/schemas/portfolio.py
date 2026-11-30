from datetime import datetime
from decimal import Decimal
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


class PortfolioCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255, description="Portfolio display name")
    base_currency: str = Field(default="USD", min_length=3, max_length=10, description="Base currency code")
    description: Optional[str] = Field(default=None, description="Optional investment thesis or description")
    initial_cash: Decimal = Field(default=Decimal("10000.00"), ge=Decimal("0.0"), description="Starting cash deposit")


class PortfolioUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=255)
    description: Optional[str] = None
    is_active: Optional[bool] = None


class PortfolioResponse(BaseModel):
    id: str
    user_id: str
    name: str
    base_currency: str
    description: Optional[str]
    cash: float
    is_active: bool
    created_at: datetime
    updated_at: datetime


class HoldingResponse(BaseModel):
    id: str
    asset_id: str
    symbol: str
    name: str
    asset_type: str
    exchange: str
    quantity: float
    average_cost: float
    current_price: float
    current_value: float
    unrealized_pnl: float
    unrealized_pnl_percent: float
    weight: float
    updated_at: str


class PortfolioSummaryResponse(BaseModel):
    portfolio: Dict[str, Any]
    holdings: List[HoldingResponse]
