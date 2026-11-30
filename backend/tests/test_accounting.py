from decimal import Decimal
import pytest
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.portfolio import Portfolio
from app.models.holding import Holding
from app.models.transaction import TransactionType
from app.services.portfolio_service import portfolio_service
from app.services.transaction_service import transaction_service


@pytest.mark.asyncio
async def test_portfolio_creation_and_deposit(db_session: AsyncSession, test_user):
    p = await portfolio_service.create_portfolio(
        db=db_session,
        user_id=test_user.id,
        name="Retirement Fund",
        initial_cash=Decimal("50000.00"),
    )
    assert p.id is not None
    assert p.cash == Decimal("50000.00")


@pytest.mark.asyncio
async def test_buy_and_average_cost_accounting(db_session: AsyncSession, test_user):
    p = await portfolio_service.create_portfolio(
        db=db_session,
        user_id=test_user.id,
        name="Equity Growth",
        initial_cash=Decimal("10000.00"),
    )

    # 1. First BUY: 10 shares @ $100 + $5 fee = $1005 total cost. Avg cost = (1000 + 5) / 10 = $100.50
    tx1 = await transaction_service.execute_transaction(
        db=db_session,
        user_id=test_user.id,
        portfolio_id=p.id,
        tx_type=TransactionType.BUY,
        quantity=Decimal("10.0"),
        price=Decimal("100.00"),
        fees=Decimal("5.00"),
        symbol="AAPL",
    )
    assert tx1.type == TransactionType.BUY

    h_res = await db_session.execute(select(Holding).where(Holding.portfolio_id == p.id))
    h = h_res.scalar_one()
    assert h.quantity == Decimal("10.0")
    assert h.average_cost == Decimal("100.5000")
    assert p.cash == Decimal("8995.0000")

    # 2. Second BUY: 10 shares @ $150 + $5 fee.
    # Total new cost = (10 * 100.50) + (10 * 150) + 5 = 1005 + 1500 + 5 = $2510.
    # New qty = 20 -> New avg cost = 2510 / 20 = $125.50
    await transaction_service.execute_transaction(
        db=db_session,
        user_id=test_user.id,
        portfolio_id=p.id,
        tx_type=TransactionType.BUY,
        quantity=Decimal("10.0"),
        price=Decimal("150.00"),
        fees=Decimal("5.00"),
        symbol="AAPL",
    )
    await db_session.refresh(h)
    assert h.quantity == Decimal("20.0")
    assert h.average_cost == Decimal("125.5000")


@pytest.mark.asyncio
async def test_sell_preserves_average_cost(db_session: AsyncSession, test_user):
    p = await portfolio_service.create_portfolio(
        db=db_session,
        user_id=test_user.id,
        name="Trading Pot",
        initial_cash=Decimal("10000.00"),
    )
    # Buy 20 shares @ $100
    await transaction_service.execute_transaction(
        db=db_session,
        user_id=test_user.id,
        portfolio_id=p.id,
        tx_type=TransactionType.BUY,
        quantity=Decimal("20.0"),
        price=Decimal("100.00"),
        symbol="NVDA",
    )

    # Sell 10 shares @ $140
    # Rule (Section 13): "Do not incorrectly recalculate average cost using the selling price."
    await transaction_service.execute_transaction(
        db=db_session,
        user_id=test_user.id,
        portfolio_id=p.id,
        tx_type=TransactionType.SELL,
        quantity=Decimal("10.0"),
        price=Decimal("140.00"),
        symbol="NVDA",
    )

    h_res = await db_session.execute(select(Holding).where(Holding.portfolio_id == p.id))
    h = h_res.scalar_one()
    assert h.quantity == Decimal("10.0")
    assert h.average_cost == Decimal("100.0000")  # Average cost remains $100.00!
    # Proceeds = 10 * 140 = $1400. Cash was 10000 - 2000 = 8000 -> 8000 + 1400 = 9400
    assert p.cash == Decimal("9400.0000")


@pytest.mark.asyncio
async def test_selling_more_than_holding_rejected(db_session: AsyncSession, test_user):
    p = await portfolio_service.create_portfolio(
        db=db_session,
        user_id=test_user.id,
        name="Strict Portfolio",
        initial_cash=Decimal("1000.00"),
    )
    await transaction_service.execute_transaction(
        db=db_session,
        user_id=test_user.id,
        portfolio_id=p.id,
        tx_type=TransactionType.BUY,
        quantity=Decimal("5.0"),
        price=Decimal("100.00"),
        symbol="MSFT",
    )

    with pytest.raises(HTTPException) as exc:
        await transaction_service.execute_transaction(
            db=db_session,
            user_id=test_user.id,
            portfolio_id=p.id,
            tx_type=TransactionType.SELL,
            quantity=Decimal("10.0"),  # Only have 5!
            price=Decimal("110.00"),
            symbol="MSFT",
        )
    assert exc.value.status_code == 400
    assert "Cannot sell" in exc.value.detail


@pytest.mark.asyncio
async def test_cash_withdrawal_overdraft_rejected(db_session: AsyncSession, test_user):
    p = await portfolio_service.create_portfolio(
        db=db_session,
        user_id=test_user.id,
        name="Cash Account",
        initial_cash=Decimal("500.00"),
    )

    with pytest.raises(HTTPException) as exc:
        await transaction_service.execute_transaction(
            db=db_session,
            user_id=test_user.id,
            portfolio_id=p.id,
            tx_type=TransactionType.WITHDRAWAL,
            quantity=Decimal("1.0"),
            price=Decimal("1000.00"),  # Only have $500!
        )
    assert exc.value.status_code == 400
    assert "Insufficient cash" in exc.value.detail
