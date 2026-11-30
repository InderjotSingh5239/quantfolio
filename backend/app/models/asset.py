import uuid
from datetime import datetime, timezone
import enum
from typing import List, Optional, TYPE_CHECKING
from sqlalchemy import String, DateTime, Enum, UniqueConstraint, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base

if TYPE_CHECKING:
    from app.models.holding import Holding
    from app.models.transaction import Transaction
    from app.models.price_bar import PriceBar


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class AssetType(str, enum.Enum):
    STOCK = "STOCK"
    ETF = "ETF"
    CRYPTO = "CRYPTO"


class Asset(Base):
    __tablename__ = "assets"
    __table_args__ = (
        UniqueConstraint("symbol", "exchange", "asset_type", name="uq_asset_symbol_exchange_type"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    symbol: Mapped[str] = mapped_column(String(20), index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    asset_type: Mapped[AssetType] = mapped_column(Enum(AssetType), nullable=False)
    exchange: Mapped[str] = mapped_column(String(50), nullable=False, default="NASDAQ")
    currency: Mapped[str] = mapped_column(String(10), nullable=False, default="USD")
    provider_symbol: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    metadata_json: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    # Relationships
    holdings: Mapped[List["Holding"]] = relationship("Holding", back_populates="asset")
    transactions: Mapped[List["Transaction"]] = relationship("Transaction", back_populates="asset")
    price_bars: Mapped[List["PriceBar"]] = relationship("PriceBar", back_populates="asset", cascade="all, delete-orphan")
