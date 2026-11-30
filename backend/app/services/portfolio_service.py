from datetime import datetime, timezone, timedelta
from decimal import Decimal
from typing import List, Optional, Dict, Any
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException, status

from app.models.portfolio import Portfolio
from app.models.holding import Holding
from app.models.asset import Asset, AssetType
from app.models.transaction import Transaction, TransactionType
from app.models.snapshot import PortfolioSnapshot
from app.services.transaction_service import transaction_service
from app.services.market_data_service import market_data_service


class PortfolioService:
    """
    Portfolio Management and Aggregation Service.
    """

    async def create_portfolio(
        self,
        db: AsyncSession,
        user_id: str,
        name: str,
        base_currency: str = "USD",
        description: Optional[str] = None,
        initial_cash: Decimal = Decimal("10000.00"),
    ) -> Portfolio:
        portfolio = Portfolio(
            user_id=user_id,
            name=name.strip(),
            base_currency=base_currency.upper().strip(),
            description=description,
            cash=Decimal("0.0"),
        )
        db.add(portfolio)
        await db.flush()

        # Initial cash deposit
        if initial_cash > Decimal("0.0"):
            await transaction_service.execute_transaction(
                db=db,
                user_id=user_id,
                portfolio_id=portfolio.id,
                tx_type=TransactionType.DEPOSIT,
                quantity=Decimal("1.0"),
                price=initial_cash,
                notes="Initial portfolio funding deposit",
            )

        await db.commit()
        await db.refresh(portfolio)
        return portfolio

    async def get_user_portfolios(self, db: AsyncSession, user_id: str) -> List[Portfolio]:
        res = await db.execute(
            select(Portfolio).where(and_(Portfolio.user_id == user_id, Portfolio.is_active.is_(True)))
        )
        return res.scalars().all()

    async def get_portfolio_by_id(
        self, db: AsyncSession, user_id: str, portfolio_id: str
    ) -> Portfolio:
        res = await db.execute(
            select(Portfolio).where(and_(Portfolio.id == portfolio_id, Portfolio.user_id == user_id))
        )
        p = res.scalar_one_or_none()
        if not p:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Portfolio was not found or access is denied.",
            )
        return p

    async def get_portfolio_summary(
        self, db: AsyncSession, user_id: str, portfolio_id: str
    ) -> Dict[str, Any]:
        portfolio = await self.get_portfolio_by_id(db, user_id, portfolio_id)
        
        # Refresh current holdings prices
        await transaction_service.refresh_portfolio_holdings_and_snapshot(db, portfolio)

        # Query holdings with asset metadata
        h_res = await db.execute(
            select(Holding, Asset)
            .join(Asset, Holding.asset_id == Asset.id)
            .where(Holding.portfolio_id == portfolio.id)
        )
        holdings_data = h_res.all()

        total_holdings_val = sum(h.current_value for h, _ in holdings_data)
        total_portfolio_val = portfolio.cash + total_holdings_val
        total_cost_basis = sum(h.quantity * h.average_cost for h, _ in holdings_data)
        total_unrealized_pnl = total_holdings_val - total_cost_basis
        total_unrealized_pct = (
            float((total_unrealized_pnl / total_cost_basis) * 100) if total_cost_basis > 0 else 0.0
        )

        holdings_list = []
        for h, a in holdings_data:
            weight = float(h.current_value / total_portfolio_val) if total_portfolio_val > 0 else 0.0
            holdings_list.append({
                "id": h.id,
                "asset_id": a.id,
                "symbol": a.symbol,
                "name": a.name,
                "asset_type": a.asset_type.value,
                "exchange": a.exchange,
                "quantity": float(h.quantity),
                "average_cost": float(h.average_cost),
                "current_price": float(h.current_price),
                "current_value": float(h.current_value),
                "unrealized_pnl": float(h.unrealized_pnl),
                "unrealized_pnl_percent": float(h.unrealized_pnl_percent),
                "weight": round(weight, 4),
                "updated_at": h.updated_at.isoformat(),
            })

        return {
            "portfolio": {
                "id": portfolio.id,
                "name": portfolio.name,
                "base_currency": portfolio.base_currency,
                "description": portfolio.description,
                "cash": float(portfolio.cash),
                "total_value": float(total_portfolio_val),
                "invested_capital": float(total_holdings_val),
                "total_cost_basis": float(total_cost_basis),
                "unrealized_pnl": float(total_unrealized_pnl),
                "unrealized_pnl_percent": round(total_unrealized_pct, 2),
                "created_at": portfolio.created_at.isoformat(),
            },
            "holdings": sorted(holdings_list, key=lambda x: x["current_value"], reverse=True),
        }

    async def seed_demo_portfolio_if_needed(self, db: AsyncSession, user_id: str) -> Portfolio:
        """Seed a representative demo portfolio if user has no portfolios."""
        portfolios = await self.get_user_portfolios(db, user_id)
        if portfolios:
            return portfolios[0]

        # Create "Tech & Crypto Growth Portfolio"
        p = await self.create_portfolio(
            db=db,
            user_id=user_id,
            name="Alpha Growth & Crypto Barbell",
            base_currency="USD",
            description="Diversified barbell portfolio combining mega-cap tech innovators with blue-chip digital assets.",
            initial_cash=Decimal("200000.00"),
        )

        # Seed realistic transactions
        demo_allocations = [
            ("AAPL", "stock", Decimal("50.0"), Decimal("210.00"), Decimal("5.0")),
            ("MSFT", "stock", Decimal("40.0"), Decimal("405.00"), Decimal("5.0")),
            ("NVDA", "stock", Decimal("120.0"), Decimal("115.00"), Decimal("5.0")),
            ("SPY", "etf", Decimal("50.0"), Decimal("530.00"), Decimal("5.0")),
            ("QQQ", "etf", Decimal("40.0"), Decimal("460.00"), Decimal("5.0")),
            ("BTC", "crypto", Decimal("0.35"), Decimal("58000.00"), Decimal("10.0")),
            ("ETH", "crypto", Decimal("4.0"), Decimal("2450.00"), Decimal("10.0")),
            ("SOL", "crypto", Decimal("35.0"), Decimal("130.00"), Decimal("5.0")),
        ]

        # Backdated timestamps to generate rich historical equity curve
        base_time = datetime.now(timezone.utc) - timedelta(days=120)
        for sym, atype, qty, price, fees in demo_allocations:
            await transaction_service.execute_transaction(
                db=db,
                user_id=user_id,
                portfolio_id=p.id,
                tx_type=TransactionType.BUY,
                quantity=qty,
                price=price,
                fees=fees,
                symbol=sym,
                asset_type=atype,
                timestamp=base_time + timedelta(days=5),
                notes=f"Initial demo allocation in {sym}",
            )

        return p


portfolio_service = PortfolioService()
