from typing import List, Dict, Any, Optional
import math
import numpy as np
from app.quant.validation import sanitize_series, sanitize_float


def run_monte_carlo_simulation(
    initial_value: float,
    historical_returns: np.ndarray,
    horizon_days: int = 90,
    num_simulations: int = 5000,
    target_value: Optional[float] = None,
) -> Dict[str, Any]:
    """
    Vectorized Monte Carlo portfolio value projection.
    
    Generates:
      - Percentile trajectory paths (5th, 25th, 50th, 75th, 95th)
      - Terminal value distribution and metrics
      - Probability of loss (final value < initial value)
      - Probability of exceeding target value
    """
    r = sanitize_series(historical_returns)
    init_val = max(sanitize_float(initial_value), 1.0)
    sim_count = max(min(num_simulations, 10000), 500)
    steps = max(min(horizon_days, 365), 10)

    if len(r) < 5:
        # Fallback calibrated parameters if limited return history
        mu = 0.08 / 252.0
        sigma = 0.18 / math.sqrt(252.0)
    else:
        mu = float(np.mean(r))
        sigma = float(np.std(r, ddof=1))
        if sigma <= 1e-6:
            sigma = 0.15 / math.sqrt(252.0)

    # Vectorized Geometric Brownian Motion simulation matrix: (sim_count, steps)
    # Drift adjustment: (mu - 0.5 * sigma^2)
    drift = mu - 0.5 * (sigma**2)
    shock = np.random.normal(0.0, 1.0, size=(sim_count, steps))
    daily_log_returns = drift + sigma * shock

    # Cumulative growth trajectories: (sim_count, steps + 1)
    cum_log_returns = np.cumsum(daily_log_returns, axis=1)
    trajectories = init_val * np.exp(cum_log_returns)
    # Prepend initial value
    trajectories = np.hstack([np.full((sim_count, 1), init_val), trajectories])

    # Percentile trajectories across simulation steps
    pct_5 = np.percentile(trajectories, 5, axis=0)
    pct_25 = np.percentile(trajectories, 25, axis=0)
    pct_50 = np.percentile(trajectories, 50, axis=0)  # Median
    pct_75 = np.percentile(trajectories, 75, axis=0)
    pct_95 = np.percentile(trajectories, 95, axis=0)

    # Terminal values at end of horizon
    terminal_values = trajectories[:, -1]
    expected_terminal = float(np.mean(terminal_values))
    median_terminal = float(np.median(terminal_values))
    worst_5th = float(np.percentile(terminal_values, 5))
    best_95th = float(np.percentile(terminal_values, 95))

    prob_loss = float(np.mean(terminal_values < init_val))
    prob_target = 0.0
    if target_value is not None and target_value > 0:
        prob_target = float(np.mean(terminal_values >= target_value))

    # Histogram distribution (20 bins)
    hist, bin_edges = np.histogram(terminal_values, bins=20)
    distribution = [
        {
            "bin_start": round(float(bin_edges[i]), 2),
            "bin_end": round(float(bin_edges[i + 1]), 2),
            "count": int(hist[i]),
        }
        for i in range(len(hist))
    ]

    return {
        "parameters": {
            "initial_value": round(init_val, 2),
            "horizon_days": steps,
            "num_simulations": sim_count,
            "target_value": round(target_value, 2) if target_value else None,
        },
        "summary": {
            "expected_terminal_value": round(expected_terminal, 2),
            "median_terminal_value": round(median_terminal, 2),
            "worst_5th_percentile": round(worst_5th, 2),
            "best_95th_percentile": round(best_95th, 2),
            "probability_of_loss": round(prob_loss * 100, 2),
            "probability_of_target": round(prob_target * 100, 2) if target_value else None,
        },
        "fan_chart": {
            "days": list(range(steps + 1)),
            "percentile_5": [round(float(v), 2) for v in pct_5],
            "percentile_25": [round(float(v), 2) for v in pct_25],
            "percentile_50": [round(float(v), 2) for v in pct_5],
            "percentile_75": [round(float(v), 2) for v in pct_75],
            "percentile_95": [round(float(v), 2) for v in pct_95],
        },
        "distribution": distribution,
        "disclaimer": "Monte Carlo simulations are scenario models based on historical parameters and do not forecast future performance with certainty.",
    }


def run_stress_testing(
    portfolio_value: float,
    asset_breakdown: List[Dict[str, Any]],  # [{"symbol": "AAPL", "type": "stock", "value": 5000.0}, ...]
) -> List[Dict[str, Any]]:
    """
    Run predefined historical and hypothetical stress test scenarios.
    """
    val = max(sanitize_float(portfolio_value), 0.0)
    if val <= 0.0 or not asset_breakdown:
        return []

    # Calculate equity and crypto components
    equity_val = sum(a["value"] for a in asset_breakdown if a.get("type", "").lower() in ("stock", "etf"))
    crypto_val = sum(a["value"] for a in asset_breakdown if a.get("type", "").lower() == "crypto")
    cash_val = sum(a["value"] for a in asset_breakdown if a.get("type", "").lower() == "cash")

    scenarios = [
        {
            "name": "Equity Correction (-10%)",
            "description": "Standard market pullback in global equity markets.",
            "equity_shock": -0.10,
            "crypto_shock": -0.15,
        },
        {
            "name": "Equity Bear Market (-20%)",
            "description": "Broad equity selloff / recessionary scenario.",
            "equity_shock": -0.20,
            "crypto_shock": -0.35,
        },
        {
            "name": "Crypto Winter (-30%)",
            "description": "Sharp macroeconomic tightening impacting risk-on crypto assets.",
            "equity_shock": -0.05,
            "crypto_shock": -0.30,
        },
        {
            "name": "Black Swan Crypto Crash (-50%)",
            "description": "Severe liquidity crisis across digital asset markets.",
            "equity_shock": -0.08,
            "crypto_shock": -0.50,
        },
        {
            "name": "Global Stagflation & Vol Shock",
            "description": "Simultaneous equity and crypto contraction with safe-haven cash resilience.",
            "equity_shock": -0.15,
            "crypto_shock": -0.25,
        },
    ]

    results = []
    for sc in scenarios:
        stressed_equity = equity_val * (1.0 + sc["equity_shock"])
        stressed_crypto = crypto_val * (1.0 + sc["crypto_shock"])
        stressed_total = stressed_equity + stressed_crypto + cash_val
        dollar_loss = val - stressed_total
        pct_loss = (dollar_loss / val) * 100.0 if val > 0 else 0.0

        results.append({
            "scenario": sc["name"],
            "description": sc["description"],
            "current_value": round(val, 2),
            "stressed_value": round(stressed_total, 2),
            "loss_amount": round(dollar_loss, 2),
            "loss_percentage": round(pct_loss, 2),
        })

    return results
