from typing import Dict, Any, Optional
import numpy as np
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException, status

from app.models.snapshot import PortfolioSnapshot
from app.services.portfolio_service import portfolio_service
from app.quant.monte_carlo import run_monte_carlo_simulation, run_stress_testing
from app.quant.returns import calculate_simple_returns


class SimulationService:
    """
    Simulation Service coordinating Monte Carlo projections and scenario stress testing.
    """

    async def simulate(
        self,
        db: AsyncSession,
        user_id: str,
        portfolio_id: str,
        horizon_days: int = 90,
        num_simulations: int = 5000,
        target_value: Optional[float] = None,
    ) -> Dict[str, Any]:
        summary = await portfolio_service.get_portfolio_summary(db, user_id, portfolio_id)
        current_val = summary["portfolio"]["total_value"]
        if current_val <= 0:
            current_val = 10000.0

        # Retrieve historical returns
        snaps_res = await db.execute(
            select(PortfolioSnapshot)
            .where(PortfolioSnapshot.portfolio_id == portfolio_id)
            .order_by(PortfolioSnapshot.timestamp.asc())
        )
        snapshots = snaps_res.scalars().all()

        if len(snapshots) >= 5:
            val_arr = np.array([float(s.total_value) for s in snapshots], dtype=np.float64)
            returns = calculate_simple_returns(val_arr)
        else:
            returns = np.random.normal(0.0004, 0.012, 180)

        # 1. Run Monte Carlo simulation
        mc_result = run_monte_carlo_simulation(
            initial_value=current_val,
            historical_returns=returns,
            horizon_days=horizon_days,
            num_simulations=num_simulations,
            target_value=target_value,
        )

        # 2. Run Stress Testing Scenarios
        breakdown = [
            {"symbol": h["symbol"], "type": h["asset_type"], "value": h["current_value"]}
            for h in summary["holdings"]
        ]
        if summary["portfolio"]["cash"] > 0:
            breakdown.append({"symbol": "CASH", "type": "cash", "value": summary["portfolio"]["cash"]})

        stress_results = run_stress_testing(current_val, breakdown)

        return {
            "simulation": mc_result,
            "stress_testing": stress_results,
        }


simulation_service = SimulationService()
