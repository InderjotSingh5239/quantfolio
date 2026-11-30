from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING
from sqlalchemy import String, Numeric, DateTime, ForeignKey, Index, PrimaryKeyConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base

if TYPE_CHECKING:
    from app.models.asset import Asset


class PriceBar(Base):
    __tablename__ = "price_bars"
    __table_args__ = (
        PrimaryKeyConstraint("asset_id", "timestamp", "interval", name="pk_price_bars"),
        Index("ix_price_bars_asset_timestamp", "asset_id", "timestamp"),
    )

    asset_id: Mapped[str] = mapped_column(String(36), ForeignKey("assets.id", ondelete="CASCADE"), nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    interval: Mapped[str] = mapped_column(String(10), nullable=False, default="1d")
    open: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    high: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    low: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    close: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    volume: Mapped[Decimal] = mapped_column(Numeric(24, 4), nullable=False, default=Decimal("0.0"))
    provider: Mapped[str] = mapped_column(String(50), nullable=False, default="alpaca")

    # Relationships
    asset: Mapped["Asset"] = relationship("Asset", back_populates="price_bars")
