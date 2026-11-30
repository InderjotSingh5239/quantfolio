import uuid
from datetime import datetime, timezone
from decimal import Decimal
import enum
from typing import Optional, TYPE_CHECKING
from sqlalchemy import String, Numeric, Boolean, DateTime, ForeignKey, Enum, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.portfolio import Portfolio


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class AlertType(str, enum.Enum):
    MAX_DRAWDOWN = "MAX_DRAWDOWN"
    VOLATILITY_SPIKE = "VOLATILITY_SPIKE"
    CONCENTRATION_LIMIT = "CONCENTRATION_LIMIT"
    PRICE_THRESHOLD = "PRICE_THRESHOLD"


class Alert(Base):
    __tablename__ = "alerts"
    __table_args__ = (
        Index("ix_alerts_portfolio_enabled", "portfolio_id", "enabled"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    portfolio_id: Mapped[str] = mapped_column(String(36), ForeignKey("portfolios.id", ondelete="CASCADE"), index=True, nullable=False)
    type: Mapped[AlertType] = mapped_column(Enum(AlertType), nullable=False)
    threshold: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    last_triggered_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="alerts")
    portfolio: Mapped["Portfolio"] = relationship("Portfolio", back_populates="alerts")
