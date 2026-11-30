from typing import List, Dict, Any, Optional
import numpy as np
import cvxpy as cp
from app.core.logging import logger
from app.quant.covariance import calculate_regularized_covariance
from app.quant.validation import sanitize_float


class OptimizationError(Exception):
    pass


def optimize_portfolio(
    expected_returns: np.ndarray,
    covariance_matrix: np.ndarray,
    method: str = "max_sharpe",  # "max_sharpe", "min_variance", "target_return", "risk_parity"
    target_return: Optional[float] = None,
    min_weight: float = 0.0,
    max_weight: float = 1.0,
    risk_free_rate: float = 0.045,
) -> Dict[str, Any]:
    """
    CVXPY-powered mathematical portfolio optimizer.
    
    Supports:
      - Minimum Variance (min_variance)
      - Mean-Variance Target Return (target_return)
      - Tangency / Maximum Sharpe (max_sharpe)
      - Equal Risk Contribution / Risk Parity (risk_parity)
    """
    mu = np.asarray(expected_returns, dtype=np.float64)
    N = len(mu)
    if N == 0:
        raise OptimizationError("At least one asset is required for optimization.")
    if N == 1:
        return {
            "weights": [1.0],
            "expected_return": sanitize_float(mu[0]),
            "expected_volatility": sanitize_float(np.sqrt(covariance_matrix[0, 0])),
            "sharpe_ratio": sanitize_float((mu[0] - risk_free_rate) / max(np.sqrt(covariance_matrix[0, 0]), 1e-6)),
            "method": method,
            "status": "optimal",
        }

    # Clean & regularize covariance
    Sigma = calculate_regularized_covariance(covariance_matrix)

    # Validate bounds
    if min_weight * N > 1.0:
        raise OptimizationError(f"Infeasible constraints: min_weight={min_weight} across {N} assets exceeds 1.0.")
    if max_weight * N < 1.0:
        raise OptimizationError(f"Infeasible constraints: max_weight={max_weight} across {N} assets cannot sum to 1.0.")

    w = cp.Variable(N)
    portfolio_variance = cp.quad_form(w, Sigma)
    portfolio_return = mu @ w

    constraints = [
        cp.sum(w) == 1.0,
        w >= min_weight,
        w <= max_weight,
    ]

    if method == "min_variance":
        prob = cp.Problem(cp.Minimize(portfolio_variance), constraints)
        prob.solve(solver=cp.CLARABEL)
        if prob.status not in ("optimal", "optimal_inaccurate"):
            raise OptimizationError(f"Minimum variance optimization failed: {prob.status}")
        weights = np.clip(w.value, 0.0, 1.0)
        weights /= np.sum(weights)

    elif method == "target_return":
        if target_return is None:
            target_return = float(np.mean(mu))
        constraints.append(portfolio_return >= target_return)
        prob = cp.Problem(cp.Minimize(portfolio_variance), constraints)
        prob.solve(solver=cp.CLARABEL)
        if prob.status not in ("optimal", "optimal_inaccurate"):
            raise OptimizationError(
                f"Target return {target_return:.2%} is infeasible under current weight bounds. Try lowering target return."
            )
        weights = np.clip(w.value, 0.0, 1.0)
        weights /= np.sum(weights)

    elif method == "risk_parity":
        # Equal Risk Contribution iterative formulation
        # Cyclical coordinate descent for Spinu (2013) risk parity objective
        weights = _solve_risk_parity(Sigma, min_weight, max_weight)

    else:  # "max_sharpe" default: solve along efficient frontier grid
        frontier = generate_efficient_frontier(
            mu, Sigma, points=30, min_weight=min_weight, max_weight=max_weight, risk_free_rate=risk_free_rate
        )
        if not frontier:
            raise OptimizationError("Could not generate valid points for Sharpe maximization.")
        best_pt = max(frontier, key=lambda pt: pt["sharpe_ratio"])
        return {
            "weights": [round(x, 4) for x in best_pt["weights"]],
            "expected_return": round(best_pt["expected_return"], 4),
            "expected_volatility": round(best_pt["expected_volatility"], 4),
            "sharpe_ratio": round(best_pt["sharpe_ratio"], 2),
            "method": "max_sharpe",
            "status": "optimal",
        }

    opt_weights = [round(float(x), 4) for x in weights]
    exp_ret = float(mu @ weights)
    exp_vol = float(np.sqrt(weights.T @ Sigma @ weights))
    sharpe = (exp_ret - risk_free_rate) / max(exp_vol, 1e-6)

    return {
        "weights": opt_weights,
        "expected_return": round(sanitize_float(exp_ret), 4),
        "expected_volatility": round(sanitize_float(exp_vol), 4),
        "sharpe_ratio": round(sanitize_float(sharpe), 2),
        "method": method,
        "status": "optimal",
    }


def generate_efficient_frontier(
    expected_returns: np.ndarray,
    covariance_matrix: np.ndarray,
    points: int = 30,
    min_weight: float = 0.0,
    max_weight: float = 1.0,
    risk_free_rate: float = 0.045,
) -> List[Dict[str, Any]]:
    """
    Generate 20 to 50 optimal points along the Markowitz Efficient Frontier.
    """
    mu = np.asarray(expected_returns, dtype=np.float64)
    N = len(mu)
    Sigma = calculate_regularized_covariance(covariance_matrix)

    # 1. Find global minimum variance return
    w_min = cp.Variable(N)
    prob_min = cp.Problem(
        cp.Minimize(cp.quad_form(w_min, Sigma)),
        [cp.sum(w_min) == 1.0, w_min >= min_weight, w_min <= max_weight],
    )
    prob_min.solve(solver=cp.CLARABEL)
    if prob_min.status not in ("optimal", "optimal_inaccurate") or w_min.value is None:
        min_ret = float(np.min(mu))
    else:
        min_ret = float(mu @ w_min.value)

    max_ret = float(np.max(mu))
    if max_ret <= min_ret:
        target_returns = np.array([min_ret])
    else:
        target_returns = np.linspace(min_ret, max_ret, points)

    frontier = []
    w = cp.Variable(N)
    for r_target in target_returns:
        constraints = [
            cp.sum(w) == 1.0,
            w >= min_weight,
            w <= max_weight,
            mu @ w >= r_target,
        ]
        prob = cp.Problem(cp.Minimize(cp.quad_form(w, Sigma)), constraints)
        try:
            prob.solve(solver=cp.CLARABEL)
            if prob.status in ("optimal", "optimal_inaccurate") and w.value is not None:
                weights = np.clip(w.value, 0.0, 1.0)
                weights /= np.sum(weights)
                pt_ret = float(mu @ weights)
                pt_vol = float(np.sqrt(weights.T @ Sigma @ weights))
                pt_sharpe = (pt_ret - risk_free_rate) / max(pt_vol, 1e-6)

                frontier.append({
                    "expected_return": round(pt_ret, 4),
                    "expected_volatility": round(pt_vol, 4),
                    "sharpe_ratio": round(pt_sharpe, 2),
                    "weights": [round(float(x), 4) for x in weights],
                })
        except Exception as e:
            continue

    return frontier


def _solve_risk_parity(Sigma: np.ndarray, min_w: float, max_w: float) -> np.ndarray:
    """Cyclical / numerical solver for equal risk contribution."""
    N = Sigma.shape[0]
    w = np.ones(N) / N
    target_risk = 1.0 / N

    for _ in range(50):
        # Marginal risk contribution: (Sigma @ w)_i
        mrc = Sigma @ w
        # Total portfolio risk: sqrt(w^T Sigma w)
        port_risk = np.sqrt(np.dot(w, mrc))
        if port_risk <= 1e-8:
            break
        # Risk contribution of asset i: w_i * (Sigma w)_i / port_risk
        rc = w * mrc / port_risk
        rc_fraction = rc / np.sum(rc)
        
        # Adjust weights inversely to risk contribution excess
        step = target_risk - rc_fraction
        w = w * (1.0 + 0.5 * step)
        w = np.clip(w, min_w, max_w)
        w /= np.sum(w)

    return w
