from datetime import datetime, timezone, timedelta
from decimal import Decimal
from typing import List, Dict, Any, Optional
import numpy as np
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException, status

from app.core.config import settings
from app.core.logging import logger
from app.models.portfolio import Portfolio
from app.models.holding import Holding
from app.models.asset import Asset
from app.services.portfolio_service import portfolio_service
from app.services.market_data_service import market_data_service
from app.quant.returns import calculate_simple_returns
from app.quant.covariance import calculate_regularized_covariance
from app.quant.optimization import (
    optimize_portfolio,
    generate_efficient_frontier,
    OptimizationError,
)


class OptimizationService:
    """
    Optimization Service orchestrating asset historical data retrieval,
    covariance estimation, CVXPY optimization, and rebalancing recommendations.
    """

    async def optimize(
        self,
        db: AsyncSession,
        user_id: str,
        portfolio_id: Optional[str] = None,
        symbols: Optional[List[str]] = None,
        method: str = "max_sharpe",
        target_return: Optional[float] = None,
        min_weight: float = 0.0,
        max_weight: float = 1.0,
        lookback_days: int = 252,
    ) -> Dict[str, Any]:
        # 1. Resolve symbols and current allocation
        asset_symbols = []
        current_weights: Dict[str, float] = {}
        total_val = 100000.0

        if portfolio_id:
            summary = await portfolio_service.get_portfolio_summary(db, user_id, portfolio_id)
            holdings = summary["holdings"]
            total_val = summary["portfolio"]["total_value"]
            for h in holdings:
                sym = h["symbol"]
                asset_symbols.append(sym)
                current_weights[sym] = h["weight"]
        elif symbols:
            asset_symbols = [s.upper().strip() for s in symbols]
            equal_w = 1.0 / len(asset_symbols) if asset_symbols else 1.0
            current_weights = {s: equal_w for s in asset_symbols}
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Either portfolio_id or a list of symbols must be provided.",
            )

        if len(asset_symbols) < 2:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="At least 2 distinct assets are required for portfolio optimization.",
            )

        # 2. Fetch historical prices
        start_date = datetime.now(timezone.utc) - timedelta(days=lookback_days + 30)
        end_date = datetime.now(timezone.utc)
        price_series: Dict[str, List[float]] = {}
        quotes: Dict[str, float] = {}

        for sym in asset_symbols:
            quote = await market_data_service.get_quote(sym, "crypto" if sym in ("BTC", "ETH", "SOL") else "stock")
            quotes[sym] = quote.price

            bars = await market_data_service.get_historical_bars(
                db=db,
                symbol=sym,
                asset_type="crypto" if sym in ("BTC", "ETH", "SOL") else "stock",
                start=start_date,
                end=end_date,
            )
            price_series[sym] = [b.close for b in bars] if bars else [quote.price] * 60

        min_len = min(len(v) for v in price_series.values())
        if min_len < 10:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Insufficient historical market data to perform mathematical optimization.",
            )

        # Aligned return matrix: (T, N)
        aligned_matrix = np.column_stack([np.array(price_series[s][-min_len:], dtype=np.float64) for s in asset_symbols])
        return_matrix = np.diff(aligned_matrix, axis=0) / aligned_matrix[:-1]
        
        # Annualized expected returns and covariance matrix
        ann_factor = 252.0
        expected_returns = np.mean(return_matrix, axis=0) * ann_factor
        cov_matrix = np.cov(return_matrix, rowvar=False) * ann_factor

        rf_rate = settings.DEFAULT_RISK_FREE_RATE

        try:
            opt_result = optimize_portfolio(
                expected_returns=expected_returns,
                covariance_matrix=cov_matrix,
                method=method,
                target_return=target_return,
                min_weight=min_weight,
                max_weight=max_weight,
                risk_free_rate=rf_rate,
            )
        except OptimizationError as e:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=str(e),
            )

        # Generate Efficient Frontier points
        frontier_points = generate_efficient_frontier(
            expected_returns=expected_returns,
            covariance_matrix=cov_matrix,
            points=30,
            min_weight=min_weight,
            max_weight=max_weight,
            risk_free_rate=rf_rate,
        )

        # 3. Calculate Rebalancing Recommendations
        opt_weights = opt_result["weights"]
        rebalancing_trades = []
        for i, sym in enumerate(asset_symbols):
            curr_w = current_weights.get(sym, 0.0)
            target_w = opt_weights[i]
            delta_w = target_w - curr_w
            delta_dollars = delta_w * total_val
            curr_p = quotes.get(sym, 100.0)
            shares_delta = delta_dollars / curr_p if curr_p > 0 else 0.0

            action = "HOLD"
            if delta_dollars > 25.0:
                action = "BUY"
            elif delta_dollars < -25.0:
                action = "SELL"

            rebalancing_trades.append({
                "symbol": sym,
                "current_weight": round(curr_w * 100, 2),
                "target_weight": round(target_w * 100, 2),
                "weight_difference": round(delta_w * 100, 2),
                "action": action,
                "suggested_amount": round(abs(delta_dollars), 2),
                "estimated_shares": round(abs(shares_delta), 4),
                "current_price": round(curr_p, 2),
            })

        return {
            "method": method,
            "status": opt_result["status"],
            "expected_annual_return": round(opt_result["expected_return"] * 100, 2),
            "expected_annual_volatility": round(opt_result["expected_volatility"] * 100, 2),
            "sharpe_ratio": opt_result["sharpe_ratio"],
            "allocations": [
                {
                    "symbol": asset_symbols[i],
                    "weight": round(opt_weights[i] * 100, 2),
                }
                for i in range(len(asset_symbols))
            ],
            "rebalancing_suggestions": rebalancing_trades,
            "efficient_frontier": frontier_points,
            "disclaimer": "Optimization outputs are purely analytical suggestions and do not constitute trading advice.",
        }


optimization_service = OptimizationService()
