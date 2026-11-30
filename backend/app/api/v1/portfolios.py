from typing import List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db, get_current_user
from app.models.user import User
from app.schemas.common import ApiResponse
from app.schemas.portfolio import (
    PortfolioCreate,
    PortfolioUpdate,
    PortfolioResponse,
    PortfolioSummaryResponse,
)
from app.core.config import settings
from app.services.portfolio_service import portfolio_service

router = APIRouter(prefix="/portfolios", tags=["Portfolios"])


@router.post("", response_model=ApiResponse[PortfolioResponse], status_code=status.HTTP_201_CREATED)
async def create_portfolio(
    payload: PortfolioCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Create a new investment portfolio for the authenticated user."""
    p = await portfolio_service.create_portfolio(
        db=db,
        user_id=current_user.id,
        name=payload.name,
        base_currency=payload.base_currency,
        description=payload.description,
        initial_cash=payload.initial_cash,
    )
    return ApiResponse(
        data=PortfolioResponse(
            id=p.id,
            user_id=p.user_id,
            name=p.name,
            base_currency=p.base_currency,
            description=p.description,
            cash=float(p.cash),
            is_active=p.is_active,
            created_at=p.created_at,
            updated_at=p.updated_at,
        )
    )


@router.get("", response_model=ApiResponse[List[PortfolioResponse]])
async def list_portfolios(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List all portfolios owned by the authenticated user."""
    portfolios = await portfolio_service.get_user_portfolios(db, current_user.id)

    return ApiResponse(
        data=[
            PortfolioResponse(
                id=p.id,
                user_id=p.user_id,
                name=p.name,
                base_currency=p.base_currency,
                description=p.description,
                cash=float(p.cash),
                is_active=p.is_active,
                created_at=p.created_at,
                updated_at=p.updated_at,
            )
            for p in portfolios
        ]
    )


@router.get("/{portfolio_id}", response_model=ApiResponse[PortfolioSummaryResponse])
async def get_portfolio(
    portfolio_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Retrieve portfolio details, holdings valuation, and aggregate P&L."""
    summary = await portfolio_service.get_portfolio_summary(db, current_user.id, portfolio_id)
    return ApiResponse(data=summary)


@router.patch("/{portfolio_id}", response_model=ApiResponse[PortfolioResponse])
async def update_portfolio(
    portfolio_id: str,
    payload: PortfolioUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Update portfolio metadata."""
    p = await portfolio_service.get_portfolio_by_id(db, current_user.id, portfolio_id)
    if payload.name is not None:
        p.name = payload.name.strip()
    if payload.description is not None:
        p.description = payload.description
    if payload.is_active is not None:
        p.is_active = payload.is_active

    await db.commit()
    await db.refresh(p)
    return ApiResponse(
        data=PortfolioResponse(
            id=p.id,
            user_id=p.user_id,
            name=p.name,
            base_currency=p.base_currency,
            description=p.description,
            cash=float(p.cash),
            is_active=p.is_active,
            created_at=p.created_at,
            updated_at=p.updated_at,
        )
    )


@router.delete("/{portfolio_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_portfolio(
    portfolio_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Soft delete or remove portfolio."""
    p = await portfolio_service.get_portfolio_by_id(db, current_user.id, portfolio_id)
    p.is_active = False
    await db.commit()
    return None


@router.post("/demo/seed", response_model=ApiResponse[PortfolioResponse])
async def seed_demo_portfolio(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Seed a sample portfolio. Disabled unless ALLOW_DEMO_PORTFOLIO_SEED=true."""
    if not settings.ALLOW_DEMO_PORTFOLIO_SEED:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "DEMO_SEED_DISABLED", "message": "Demo portfolio seeding is disabled."},
        )
    p = await portfolio_service.seed_demo_portfolio_if_needed(db, current_user.id)
    return ApiResponse(
        data=PortfolioResponse(
            id=p.id,
            user_id=p.user_id,
            name=p.name,
            base_currency=p.base_currency,
            description=p.description,
            cash=float(p.cash),
            is_active=p.is_active,
            created_at=p.created_at,
            updated_at=p.updated_at,
        )
    )
