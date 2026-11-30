from datetime import datetime
from decimal import Decimal
from typing import Optional
from pydantic import BaseModel, Field
from app.models.alert import AlertType


class AlertCreate(BaseModel):
    portfolio_id: str
    type: AlertType
    threshold: Decimal = Field(..., gt=Decimal("0.0"), description="Threshold value (e.g. 15.0 for 15% drawdown)")
    enabled: bool = True


class AlertUpdate(BaseModel):
    threshold: Optional[Decimal] = Field(default=None, gt=Decimal("0.0"))
    enabled: Optional[bool] = None


class AlertResponse(BaseModel):
    id: str
    portfolio_id: str
    type: AlertType
    threshold: float
    enabled: bool
    last_triggered_at: Optional[datetime]
    created_at: datetime
