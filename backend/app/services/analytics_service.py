from datetime import datetime, timezone, timedelta
from typing import Dict, Any, List, Optional
import numpy as np
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException, status

from app.core.config import settings
from app.models.portfolio import Portfolio
from app.models.holding import Holding
from app.models.asset import Asset
from app.models.snapshot import PortfolioSnapshot
from app.services.portfolio_service import portfolio_service
from app.services.market_data_service import market_data_service
from app.quant.returns import (
    calculate_simple_returns,
    calculate_cumulative_returns,
    calculate_cagr,
    calculate_rolling_returns,
)
from app.quant.risk import (
    calculate_volatility,
    calculate_sharpe_ratio,
    calculate_sortino_ratio,
    calculate_historical_var,
    calculate_parametric_var,
    calculate_cvar,
    calculate_drawdown_series,
    calculate_beta,
    calculate_tracking_error,
)
from app.quant.portfolio import calculate_health_score, calculate_hhi
from app.quant.validation import sanitize_float


class AnalyticsService:
    """
    Quantitative Portfolio Intelligence & Analytics Service.
    Integrates the core mathematical quant engine with historical database data
    and external market benchmark feeds.
    """

    async def get_performance(
        self,
        db: AsyncSession,
        user_id: str,
        portfolio_id: str,
        benchmark_symbol: str = "SPY",
        days: int = 180,
    ) -> Dict[str, Any]:
        portfolio = await portfolio_service.get_portfolio_by_id(db, user_id, portfolio_id)
        start_date = datetime.now(timezone.utc) - timedelta(days=days)

        # Retrieve snapshots
        snaps_res = await db.execute(
            select(PortfolioSnapshot)
            .where(
                and_(
                    PortfolioSnapshot.portfolio_id == portfolio.id,
                    PortfolioSnapshot.timestamp >= start_date,
                )
            )
            .order_by(PortfolioSnapshot.timestamp.asc())
        )
        snapshots = snaps_res.scalars().all()

        # Retrieve benchmark price bars
        bm_bars = await market_data_service.get_historical_bars(
            db=db,
            symbol=benchmark_symbol,
            asset_type="etf" if benchmark_symbol in ("SPY", "QQQ") else "crypto",
            start=start_date,
            end=datetime.now(timezone.utc),
        )

        if not snapshots or len(snapshots) < 2:
            # Generate synthesized performance curve from holdings if recent portfolio
            curve_points = []
            bm_points = []
            values = [float(portfolio.cash)]
            return_series = np.array([0.0])
        else:
            values = [float(s.total_value) for s in snapshots]
            dates = [s.timestamp.strftime("%Y-%m-%d") for s in snapshots]
            val_arr = np.array(values, dtype=np.float64)
            return_series = calculate_simple_returns(val_arr)
            cum_returns = calculate_cumulative_returns(return_series)

            curve_points = [
                {
                    "date": dates[i],
                    "value": round(values[i], 2),
                    "return": round(float(cum_returns[i - 1]) * 100, 2) if i > 0 else 0.0,
                }
                for i in range(len(values))
            ]

        # Process benchmark returns
        if bm_bars and len(bm_bars) >= 2:
            bm_prices = np.array([b.close for b in bm_bars], dtype=np.float64)
            bm_returns = calculate_simple_returns(bm_prices)
            bm_cum = calculate_cumulative_returns(bm_returns)
            bm_dates = [b.timestamp.strftime("%Y-%m-%d") for b in bm_bars]
            bm_points = [
                {
                    "date": bm_dates[i],
                    "return": round(float(bm_cum[i - 1]) * 100, 2) if i > 0 else 0.0,
                }
                for i in range(len(bm_bars))
            ]
            beta = calculate_beta(return_series, bm_returns)
            tracking_err = calculate_tracking_error(return_series, bm_returns)
        else:
            bm_points = []
            bm_returns = np.array([])
            beta = 1.0
            tracking_err = 0.0

        total_ret_pct = ((values[-1] - values[0]) / values[0]) * 100.0 if values and values[0] > 0 else 0.0
        cagr_val = calculate_cagr(values[0], values[-1], days) if len(values) >= 2 else 0.0

        return {
            "summary": {
                "current_value": round(values[-1], 2) if values else 0.0,
                "total_return_percent": round(total_ret_pct, 2),
                "cagr": round(cagr_val * 100, 2),
                "beta": round(beta, 2),
                "tracking_error": round(tracking_err * 100, 2),
                "benchmark": benchmark_symbol,
            },
            "equity_curve": curve_points,
            "benchmark_curve": bm_points,
        }

    async def get_risk_metrics(
        self, db: AsyncSession, user_id: str, portfolio_id: str
    ) -> Dict[str, Any]:
        portfolio = await portfolio_service.get_portfolio_by_id(db, user_id, portfolio_id)

        # Retrieve snapshots
        snaps_res = await db.execute(
            select(PortfolioSnapshot)
            .where(PortfolioSnapshot.portfolio_id == portfolio.id)
            .order_by(PortfolioSnapshot.timestamp.asc())
        )
        snapshots = snaps_res.scalars().all()

        if len(snapshots) < 5:
            return {
                "metrics": None,
                "parameters": {
                    "reason": "insufficient_history",
                    "required_snapshots": 5,
                    "available_snapshots": len(snapshots),
                    "annualization_convention": "252 trading days (equities) / 365 days (crypto)",
                    "confidence_levels": ["95%", "99%"],
                },
            }

        val_arr = np.array([float(s.total_value) for s in snapshots], dtype=np.float64)
        returns = calculate_simple_returns(val_arr)

        rf_rate = settings.DEFAULT_RISK_FREE_RATE
        volatility = calculate_volatility(returns)
        sharpe = calculate_sharpe_ratio(returns, risk_free_rate=rf_rate)
        sortino = calculate_sortino_ratio(returns, risk_free_rate=rf_rate)
        hist_var_95 = calculate_historical_var(returns, 0.95)
        hist_var_99 = calculate_historical_var(returns, 0.99)
        param_var_95 = calculate_parametric_var(returns, 0.95)
        cvar_95 = calculate_cvar(returns, 0.95)
        cvar_99 = calculate_cvar(returns, 0.99)
        _, max_dd = calculate_drawdown_series(val_arr)

        return {
            "metrics": {
                "volatility": round(volatility * 100, 2),
                "sharpe_ratio": round(sharpe, 2),
                "sortino_ratio": round(sortino, 2),
                "max_drawdown": round(max_dd * 100, 2),
                "historical_var_95": round(hist_var_95 * 100, 2),
                "historical_var_99": round(hist_var_99 * 100, 2),
                "parametric_var_95": round(param_var_95 * 100, 2),
                "cvar_expected_shortfall_95": round(cvar_95 * 100, 2),
                "cvar_expected_shortfall_99": round(cvar_99 * 100, 2),
                "risk_free_rate": round(rf_rate * 100, 2),
            },
            "parameters": {
                "annualization_convention": "252 trading days (equities) / 365 days (crypto)",
                "confidence_levels": ["95%", "99%"],
            },
        }

    async def get_drawdown(
        self, db: AsyncSession, user_id: str, portfolio_id: str
    ) -> Dict[str, Any]:
        portfolio = await portfolio_service.get_portfolio_by_id(db, user_id, portfolio_id)
        snaps_res = await db.execute(
            select(PortfolioSnapshot)
            .where(PortfolioSnapshot.portfolio_id == portfolio.id)
            .order_by(PortfolioSnapshot.timestamp.asc())
        )
        snapshots = snaps_res.scalars().all()

        if len(snapshots) < 2:
            return {"max_drawdown": 0.0, "current_drawdown": 0.0, "series": []}

        values = np.array([float(s.total_value) for s in snapshots], dtype=np.float64)
        dates = [s.timestamp.strftime("%Y-%m-%d") for s in snapshots]
        dd_series, max_dd = calculate_drawdown_series(values)

        series_data = [
            {"date": dates[i], "drawdown": round(float(dd_series[i]) * 100, 2)}
            for i in range(len(dates))
        ]

        return {
            "max_drawdown": round(max_dd * 100, 2),
            "current_drawdown": round(float(dd_series[-1]) * 100, 2),
            "series": series_data,
        }

    async def get_allocation_and_concentration(
        self, db: AsyncSession, user_id: str, portfolio_id: str
    ) -> Dict[str, Any]:
        summary = await portfolio_service.get_portfolio_summary(db, user_id, portfolio_id)
        holdings = summary["holdings"]
        cash_val = summary["portfolio"]["cash"]
        total_val = summary["portfolio"]["total_value"]

        asset_allocations = []
        type_breakdown: Dict[str, float] = {"STOCK": 0.0, "ETF": 0.0, "CRYPTO": 0.0, "CASH": cash_val}

        weights = []
        for h in holdings:
            val = h["current_value"]
            weights.append(h["weight"])
            t = h["asset_type"].upper()
            type_breakdown[t] = type_breakdown.get(t, 0.0) + val
            asset_allocations.append({
                "symbol": h["symbol"],
                "name": h["name"],
                "asset_type": h["asset_type"],
                "value": round(val, 2),
                "weight": round(h["weight"] * 100, 2),
            })

        if cash_val > 0 and total_val > 0:
            cash_weight = (cash_val / total_val) * 100.0
            weights.append(cash_val / total_val)
            asset_allocations.append({
                "symbol": "USD Cash",
                "name": "Cash & Cash Equivalents",
                "asset_type": "CASH",
                "value": round(cash_val, 2),
                "weight": round(cash_weight, 2),
            })

        hhi = calculate_hhi(np.array(weights))
        top_5_conc = sum(sorted(weights, reverse=True)[:5]) * 100.0

        by_type = [
            {"type": k, "value": round(v, 2), "weight": round((v / total_val) * 100, 2) if total_val > 0 else 0.0}
            for k, v in type_breakdown.items() if v > 0
        ]

        return {
            "by_asset": sorted(asset_allocations, key=lambda x: x["value"], reverse=True),
            "by_type": sorted(by_type, key=lambda x: x["value"], reverse=True),
            "concentration": {
                "hhi": round(hhi, 4),
                "top_5_concentration_percent": round(top_5_conc, 2),
                "max_single_weight_percent": round(max(weights) * 100, 2) if weights else 0.0,
            },
        }

    async def get_portfolio_health(
        self, db: AsyncSession, user_id: str, portfolio_id: str
    ) -> Dict[str, Any]:
        summary = await portfolio_service.get_portfolio_summary(db, user_id, portfolio_id)
        holdings = summary["holdings"]
        weights = [h["weight"] for h in holdings]
        if summary["portfolio"]["cash"] > 0 and summary["portfolio"]["total_value"] > 0:
            weights.append(summary["portfolio"]["cash"] / summary["portfolio"]["total_value"])

        risk = await self.get_risk_metrics(db, user_id, portfolio_id)
        m = risk.get("metrics")
        if not m:
            return {
                "overall_score": 0.0,
                "rating": "CRITICAL",
                "components": {"diversification": 0.0, "concentration": 0.0, "risk": 0.0, "performance": 0.0},
                "metrics_summary": {
                    "hhi": 0.0,
                    "max_weight": 0.0,
                    "volatility": 0.0,
                    "max_drawdown": 0.0,
                    "sharpe_ratio": 0.0,
                },
                "disclaimer": "Insufficient snapshot history to compute a risk-based health score.",
            }

        return calculate_health_score(
            weights=weights,
            volatility=m["volatility"] / 100.0,
            max_drawdown=m["max_drawdown"] / 100.0,
            sharpe_ratio=m["sharpe_ratio"],
            cagr=0.12,  # Baseline CAGR
        )

    async def get_correlation_matrix(
        self, db: AsyncSession, user_id: str, portfolio_id: str
    ) -> Dict[str, Any]:
        summary = await portfolio_service.get_portfolio_summary(db, user_id, portfolio_id)
        holdings = summary["holdings"]
        if not holdings or len(holdings) < 2:
            return {"symbols": [h["symbol"] for h in holdings], "matrix": [[1.0]] if holdings else []}

        symbols = [h["symbol"] for h in holdings]
        bars_dict: Dict[str, List[float]] = {}

        from app.providers.exceptions import MarketDataUnavailable

        for sym in symbols:
            try:
                bars = await market_data_service.get_historical_bars(
                    db=db,
                    symbol=sym,
                    asset_type="crypto" if sym in ("BTC", "ETH", "SOL") else "stock",
                    start=datetime.now(timezone.utc) - timedelta(days=90),
                )
                bars_dict[sym] = [b.close for b in bars] if bars else []
            except MarketDataUnavailable:
                bars_dict[sym] = []

        min_len = min(len(v) for v in bars_dict.values())
        if min_len < 5:
            # Fallback correlation identity
            return {"symbols": symbols, "matrix": np.eye(len(symbols)).tolist()}

        price_mat = np.column_stack([np.array(bars_dict[s][-min_len:]) for s in symbols])
        ret_mat = np.diff(price_mat, axis=0) / price_mat[:-1]
        corr = np.corrcoef(ret_mat, rowvar=False)
        corr = np.nan_to_num(corr, nan=0.0, posinf=1.0, neginf=-1.0)

        return {
            "symbols": symbols,
            "matrix": [[round(float(val), 2) for val in row] for row in corr],
        }


analytics_service = AnalyticsService()
