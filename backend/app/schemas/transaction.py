from datetime import datetime
from decimal import Decimal
from typing import Optional
from pydantic import BaseModel, Field
from app.models.transaction import TransactionType


class TransactionCreate(BaseModel):
    type: TransactionType
    quantity: Decimal = Field(..., gt=Decimal("0.0"), description="Quantity of shares or tokens")
    price: Decimal = Field(..., ge=Decimal("0.0"), description="Execution unit price")
    fees: Decimal = Field(default=Decimal("0.0"), ge=Decimal("0.0"), description="Transaction fees or commissions")
    symbol: Optional[str] = Field(default=None, description="Asset ticker symbol (required for BUY, SELL, DIVIDEND)")
    asset_type: Optional[str] = Field(default="stock", description="'stock', 'etf', or 'crypto'")
    notes: Optional[str] = Field(default=None, description="Optional trade notes")
    timestamp: Optional[datetime] = Field(default=None, description="Trade execution timestamp")


class TransactionResponse(BaseModel):
    id: str
    portfolio_id: str
    asset_id: Optional[str]
    symbol: Optional[str] = None
    type: TransactionType
    quantity: float
    price: float
    fees: float
    currency: str
    timestamp: datetime
    notes: Optional[str]
    created_at: datetime
