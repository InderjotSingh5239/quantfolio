from typing import List, Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_

from app.api.deps import get_db, get_current_user
from app.models.user import User
from app.models.transaction import Transaction
from app.models.asset import Asset
from app.schemas.common import ApiResponse
from app.schemas.transaction import TransactionCreate, TransactionResponse
from app.services.transaction_service import transaction_service
from app.services.portfolio_service import portfolio_service

router = APIRouter(tags=["Transactions"])


@router.post("/portfolios/{portfolio_id}/transactions", response_model=ApiResponse[TransactionResponse], status_code=status.HTTP_201_CREATED)
async def record_transaction(
    portfolio_id: str,
    payload: TransactionCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Record an atomic BUY, SELL, DEPOSIT, WITHDRAWAL, or DIVIDEND transaction.
    Automatically recomputes holdings and average cost basis.
    """
    tx = await transaction_service.execute_transaction(
        db=db,
        user_id=current_user.id,
        portfolio_id=portfolio_id,
        tx_type=payload.type,
        quantity=payload.quantity,
        price=payload.price,
        fees=payload.fees,
        symbol=payload.symbol,
        asset_type=payload.asset_type,
        notes=payload.notes,
        timestamp=payload.timestamp,
    )
    return ApiResponse(
        data=TransactionResponse(
            id=tx.id,
            portfolio_id=tx.portfolio_id,
            asset_id=tx.asset_id,
            symbol=payload.symbol,
            type=tx.type,
            quantity=float(tx.quantity),
            price=float(tx.price),
            fees=float(tx.fees),
            currency=tx.currency,
            timestamp=tx.timestamp,
            notes=tx.notes,
            created_at=tx.created_at,
        )
    )


@router.get("/portfolios/{portfolio_id}/transactions", response_model=ApiResponse[List[TransactionResponse]])
async def list_transactions(
    portfolio_id: str,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Retrieve historical transaction ledger for a portfolio."""
    await portfolio_service.get_portfolio_by_id(db, current_user.id, portfolio_id)

    q = (
        select(Transaction, Asset.symbol)
        .outerjoin(Asset, Transaction.asset_id == Asset.id)
        .where(Transaction.portfolio_id == portfolio_id)
        .order_by(Transaction.timestamp.desc())
        .limit(limit)
        .offset(offset)
    )
    res = await db.execute(q)
    rows = res.all()

    tx_list = []
    for tx, sym in rows:
        tx_list.append(
            TransactionResponse(
                id=tx.id,
                portfolio_id=tx.portfolio_id,
                asset_id=tx.asset_id,
                symbol=sym,
                type=tx.type,
                quantity=float(tx.quantity),
                price=float(tx.price),
                fees=float(tx.fees),
                currency=tx.currency,
                timestamp=tx.timestamp,
                notes=tx.notes,
                created_at=tx.created_at,
            )
        )

    return ApiResponse(data=tx_list, meta={"limit": limit, "offset": offset, "count": len(tx_list)})


@router.get("/portfolios/{portfolio_id}/holdings", response_model=ApiResponse[List[dict]])
async def get_holdings(
    portfolio_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Retrieve current portfolio holdings with live quotes."""
    summary = await portfolio_service.get_portfolio_summary(db, current_user.id, portfolio_id)
    return ApiResponse(data=summary["holdings"])
