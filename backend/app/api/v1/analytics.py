from typing import Dict, Any, List
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db, get_current_user
from app.models.user import User
from app.schemas.common import ApiResponse
from app.schemas.analytics import (
    PerformanceResponse,
    RiskMetricsResponse,
    DrawdownResponse,
    HealthScoreResponse,
)
from app.services.analytics_service import analytics_service

router = APIRouter(prefix="/portfolios", tags=["Portfolio Analytics & Intelligence"])


@router.get("/{portfolio_id}/performance", response_model=ApiResponse[PerformanceResponse])
async def get_portfolio_performance(
    portfolio_id: str,
    benchmark: str = Query(default="SPY", description="Benchmark symbol: SPY, QQQ, BTC"),
    days: int = Query(default=180, ge=30, le=1825),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Retrieve portfolio equity curve compared against benchmark."""
    perf = await analytics_service.get_performance(
        db=db,
        user_id=current_user.id,
        portfolio_id=portfolio_id,
        benchmark_symbol=benchmark,
        days=days,
    )
    return ApiResponse(data=perf)


@router.get("/{portfolio_id}/metrics", response_model=ApiResponse[RiskMetricsResponse])
async def get_portfolio_metrics(
    portfolio_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Retrieve Sharpe, Sortino, Historical VaR, CVaR, and Volatility risk metrics."""
    metrics_data = await analytics_service.get_risk_metrics(db, current_user.id, portfolio_id)
    return ApiResponse(data=metrics_data)


@router.get("/{portfolio_id}/drawdown", response_model=ApiResponse[DrawdownResponse])
async def get_portfolio_drawdown(
    portfolio_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Retrieve historical underwater drawdown chart series and Max Drawdown."""
    dd_data = await analytics_service.get_drawdown(db, current_user.id, portfolio_id)
    return ApiResponse(data=dd_data)


@router.get("/{portfolio_id}/allocation", response_model=ApiResponse[Dict[str, Any]])
async def get_portfolio_allocation(
    portfolio_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Retrieve portfolio asset diversification, sector/type weights, and concentration HHI."""
    alloc = await analytics_service.get_allocation_and_concentration(db, current_user.id, portfolio_id)
    return ApiResponse(data=alloc)


@router.get("/{portfolio_id}/health", response_model=ApiResponse[HealthScoreResponse])
async def get_portfolio_health_score(
    portfolio_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Retrieve Quantfolio 0–100 Portfolio Health Score with subcomponent ratings."""
    health = await analytics_service.get_portfolio_health(db, current_user.id, portfolio_id)
    return ApiResponse(data=health)


@router.get("/{portfolio_id}/correlation", response_model=ApiResponse[Dict[str, Any]])
async def get_portfolio_correlation(
    portfolio_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Retrieve pairwise asset correlation matrix for all active holdings."""
    corr = await analytics_service.get_correlation_matrix(db, current_user.id, portfolio_id)
    return ApiResponse(data=corr)
