from typing import List, Dict, Any
import numpy as np
from app.quant.validation import sanitize_float


def calculate_hhi(weights: np.ndarray) -> float:
    """Calculate Herfindahl-Hirschman Index: sum(w_i^2)."""
    if len(weights) == 0:
        return 1.0
    w = np.asarray(weights, dtype=np.float64)
    total = np.sum(w)
    if total <= 0:
        return 1.0
    normalized_w = w / total
    hhi = float(np.sum(normalized_w**2))
    return sanitize_float(hhi, default=1.0)


def calculate_health_score(
    weights: List[float],
    volatility: float,
    max_drawdown: float,
    sharpe_ratio: float,
    cagr: float,
) -> Dict[str, Any]:
    """
    Quantfolio Original Portfolio Health Score (0–100).
    A multidimensional evaluation score comprising:
      1. Diversification: penalizes high HHI, rewards 5+ balanced uncorrelated assets.
      2. Concentration: penalizes max single asset weight > 25%.
      3. Risk: penalizes excessive volatility (>30%) and severe drawdown (>25%).
      4. Performance: rewards strong risk-adjusted returns (Sharpe > 1.0, positive CAGR).
    """
    w_arr = np.asarray(weights, dtype=np.float64) if weights else np.array([1.0])
    total_w = np.sum(w_arr)
    if total_w > 0:
        w_norm = w_arr / total_w
    else:
        w_norm = np.array([1.0])

    # 1. Concentration Score (0-100)
    max_weight = float(np.max(w_norm)) if len(w_norm) > 0 else 1.0
    if max_weight <= 0.20:
        concentration_score = 95.0
    elif max_weight <= 0.35:
        concentration_score = 80.0
    elif max_weight <= 0.50:
        concentration_score = 65.0
    elif max_weight <= 0.70:
        concentration_score = 45.0
    else:
        concentration_score = 25.0

    # 2. Diversification Score (0-100)
    hhi = calculate_hhi(w_norm)
    # HHI for 5 equal assets is 0.20; for 10 is 0.10
    if hhi <= 0.15:
        diversification_score = 95.0
    elif hhi <= 0.25:
        diversification_score = 85.0
    elif hhi <= 0.40:
        diversification_score = 70.0
    elif hhi <= 0.60:
        diversification_score = 50.0
    else:
        diversification_score = 30.0

    # 3. Risk Score (0-100)
    # Lower vol and lower drawdown = higher score
    vol_penalty = min(volatility / 0.50, 1.0) * 50.0  # 50% vol = max penalty
    dd_penalty = min(max_drawdown / 0.40, 1.0) * 50.0   # 40% dd = max penalty
    risk_score = max(100.0 - vol_penalty - dd_penalty, 10.0)

    # 4. Performance Score (0-100)
    # Based on Sharpe and CAGR
    sharpe_comp = max(min(sharpe_ratio / 2.0, 1.0), -0.5) * 60.0  # Sharpe 2.0 = 60 pts
    cagr_comp = max(min(cagr / 0.25, 1.0), -0.5) * 40.0         # 25% CAGR = 40 pts
    performance_score = max(min(sharpe_comp + cagr_comp, 100.0), 10.0)

    # Weighted Overall Score
    overall = (
        0.25 * diversification_score
        + 0.25 * concentration_score
        + 0.30 * risk_score
        + 0.20 * performance_score
    )
    overall = round(max(min(overall, 100.0), 0.0), 1)

    # Rating label
    if overall >= 80.0:
        rating = "EXCELLENT"
    elif overall >= 65.0:
        rating = "GOOD"
    elif overall >= 50.0:
        rating = "MODERATE"
    elif overall >= 35.0:
        rating = "VULNERABLE"
    else:
        rating = "CRITICAL"

    return {
        "overall_score": overall,
        "rating": rating,
        "components": {
            "diversification": round(diversification_score, 1),
            "concentration": round(concentration_score, 1),
            "risk": round(risk_score, 1),
            "performance": round(performance_score, 1),
        },
        "metrics_summary": {
            "hhi": round(hhi, 4),
            "max_weight": round(max_weight, 4),
            "volatility": round(volatility, 4),
            "max_drawdown": round(max_drawdown, 4),
            "sharpe_ratio": round(sharpe_ratio, 2),
        },
        "disclaimer": "Quantfolio Health Score is a proprietary mathematical metric and does not constitute financial advice.",
    }
