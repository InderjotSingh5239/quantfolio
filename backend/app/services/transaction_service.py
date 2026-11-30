from datetime import datetime, timezone
from decimal import Decimal
from typing import Optional, List, Dict, Any
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException, status

from app.core.logging import logger
from app.models.portfolio import Portfolio
from app.models.holding import Holding
from app.models.asset import Asset, AssetType
from app.models.transaction import Transaction, TransactionType
from app.models.snapshot import PortfolioSnapshot
from app.services.market_data_service import market_data_service


class TransactionService:
    """
    Transaction-based Portfolio Accounting Engine.
    Enforces atomic balance updates, average-cost basis accounting,
    cash ledger consistency, and unrealized/realized P&L tracking.
    """

    async def execute_transaction(
        self,
        db: AsyncSession,
        user_id: str,
        portfolio_id: str,
        tx_type: TransactionType,
        quantity: Decimal,
        price: Decimal,
        fees: Decimal = Decimal("0.0"),
        symbol: Optional[str] = None,
        asset_type: Optional[str] = "stock",
        notes: Optional[str] = None,
        timestamp: Optional[datetime] = None,
    ) -> Transaction:
        # 1. Enforce portfolio ownership
        p_res = await db.execute(
            select(Portfolio).where(and_(Portfolio.id == portfolio_id, Portfolio.user_id == user_id))
        )
        portfolio = p_res.scalar_one_or_none()
        if not portfolio:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Portfolio not found or access unauthorized.",
            )

        if timestamp is None:
            timestamp = datetime.now(timezone.utc)

        # 2. Validation
        quantity = Decimal(str(quantity))
        price = Decimal(str(price))
        fees = Decimal(str(fees))

        if quantity < Decimal("0.0"):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Quantity cannot be negative.")
        if price < Decimal("0.0"):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Price cannot be negative.")
        if fees < Decimal("0.0"):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Fees cannot be negative.")

        asset: Optional[Asset] = None
        if tx_type in (TransactionType.BUY, TransactionType.SELL, TransactionType.DIVIDEND):
            if not symbol:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Symbol is required for {tx_type.value} transactions.",
                )
            sym = symbol.upper().strip()
            a_res = await db.execute(select(Asset).where(Asset.symbol == sym))
            asset = a_res.scalar_one_or_none()
            if not asset:
                # Auto-register asset
                atype = AssetType(asset_type.upper()) if asset_type else AssetType.STOCK
                asset = Asset(
                    symbol=sym,
                    name=f"{sym} Position",
                    asset_type=atype,
                    exchange="CRYPTO" if atype == AssetType.CRYPTO else "NASDAQ",
                    currency=portfolio.base_currency,
                )
                db.add(asset)
                await db.flush()

        # 3. Process Accounting by Transaction Type
        if tx_type == TransactionType.DEPOSIT:
            amount = price if quantity == Decimal("0.0") else quantity * price
            portfolio.cash += amount

        elif tx_type == TransactionType.WITHDRAWAL:
            amount = price if quantity == Decimal("0.0") else quantity * price
            if portfolio.cash < amount:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Insufficient cash balance for withdrawal. Available: {portfolio.cash:.2f}, Requested: {amount:.2f}",
                )
            portfolio.cash -= amount

        elif tx_type == TransactionType.DIVIDEND:
            amount = price if quantity == Decimal("0.0") else quantity * price
            portfolio.cash += amount

        elif tx_type == TransactionType.BUY:
            if quantity <= Decimal("0.0"):
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="BUY quantity must be positive.")
            total_cost = (quantity * price) + fees
            if portfolio.cash < total_cost:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Insufficient cash balance for BUY. Total cost: {total_cost:.2f}, Available cash: {portfolio.cash:.2f}",
                )
            portfolio.cash -= total_cost

            # Update holding average cost
            h_res = await db.execute(
                select(Holding).where(and_(Holding.portfolio_id == portfolio.id, Holding.asset_id == asset.id))
            )
            holding = h_res.scalar_one_or_none()

            if holding:
                old_qty = holding.quantity
                old_avg_cost = holding.average_cost
                new_qty = old_qty + quantity
                # New average cost formula (Section 13)
                new_avg_cost = ((old_qty * old_avg_cost) + (quantity * price) + fees) / new_qty
                holding.quantity = new_qty
                holding.average_cost = round(new_avg_cost, 4)
            else:
                new_avg_cost = ((quantity * price) + fees) / quantity
                holding = Holding(
                    portfolio_id=portfolio.id,
                    asset_id=asset.id,
                    quantity=quantity,
                    average_cost=round(new_avg_cost, 4),
                    current_price=price,
                    current_value=quantity * price,
                    unrealized_pnl=Decimal("0.0"),
                    unrealized_pnl_percent=Decimal("0.0"),
                )
                db.add(holding)

        elif tx_type == TransactionType.SELL:
            if quantity <= Decimal("0.0"):
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="SELL quantity must be positive.")
            
            h_res = await db.execute(
                select(Holding).where(and_(Holding.portfolio_id == portfolio.id, Holding.asset_id == asset.id))
            )
            holding = h_res.scalar_one_or_none()
            if not holding or holding.quantity < quantity:
                available = holding.quantity if holding else Decimal("0.0")
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Cannot sell {quantity} shares of {symbol}. Available holdings: {available}",
                )

            # Proceeds credited to cash
            proceeds = (quantity * price) - fees
            portfolio.cash += proceeds

            # Average cost of remaining shares remains unchanged!
            remaining_qty = holding.quantity - quantity
            if remaining_qty == Decimal("0.0"):
                await db.delete(holding)
            else:
                holding.quantity = remaining_qty

        # 4. Insert Transaction Record
        transaction = Transaction(
            portfolio_id=portfolio.id,
            asset_id=asset.id if asset else None,
            type=tx_type,
            quantity=quantity,
            price=price,
            fees=fees,
            currency=portfolio.base_currency,
            timestamp=timestamp,
            notes=notes,
        )
        db.add(transaction)
        await db.flush()

        # 5. Snapshot equity
        await self.refresh_portfolio_holdings_and_snapshot(db, portfolio)
        await db.commit()
        await db.refresh(transaction)
        return transaction

    async def refresh_portfolio_holdings_and_snapshot(
        self, db: AsyncSession, portfolio: Portfolio
    ) -> PortfolioSnapshot:
        """Update current prices, holding valuations, and record equity snapshot."""
        h_res = await db.execute(
            select(Holding).where(Holding.portfolio_id == portfolio.id)
        )
        holdings = h_res.scalars().all()

        total_holdings_value = Decimal("0.0")
        for h in holdings:
            a_res = await db.execute(select(Asset).where(Asset.id == h.asset_id))
            asset = a_res.scalar_one()
            quote = await market_data_service.get_quote(asset.symbol, asset.asset_type.value.lower())
            
            curr_price = Decimal(str(quote.price)) if quote.price > 0 else h.average_cost
            h.current_price = round(curr_price, 4)
            h.current_value = round(h.quantity * curr_price, 4)
            cost_basis = h.quantity * h.average_cost
            h.unrealized_pnl = round(h.current_value - cost_basis, 4)
            h.unrealized_pnl_percent = (
                round(((h.current_value - cost_basis) / cost_basis) * Decimal("100.0"), 2)
                if cost_basis > Decimal("0.0")
                else Decimal("0.0")
            )
            total_holdings_value += h.current_value

        total_portfolio_value = portfolio.cash + total_holdings_value

        # Calculate return from last snapshot
        prev_snap_res = await db.execute(
            select(PortfolioSnapshot)
            .where(PortfolioSnapshot.portfolio_id == portfolio.id)
            .order_by(PortfolioSnapshot.timestamp.desc())
            .limit(1)
        )
        prev_snap = prev_snap_res.scalar_one_or_none()

        daily_ret = 0.0
        cum_ret = 0.0
        if prev_snap and prev_snap.total_value > Decimal("0.0"):
            daily_ret = float((total_portfolio_value - prev_snap.total_value) / prev_snap.total_value)
            cum_ret = float((total_portfolio_value - Decimal("10000.0")) / Decimal("10000.0"))  # Baseline baseline

        snapshot = PortfolioSnapshot(
            portfolio_id=portfolio.id,
            timestamp=datetime.now(timezone.utc),
            total_value=round(total_portfolio_value, 4),
            cash=round(portfolio.cash, 4),
            daily_return=round(daily_ret, 6),
            cumulative_return=round(cum_ret, 6),
            metrics={
                "holdings_count": len(holdings),
                "cash_ratio": float(portfolio.cash / total_portfolio_value) if total_portfolio_value > 0 else 1.0,
            },
        )
        db.add(snapshot)
        return snapshot


transaction_service = TransactionService()
