import math
from typing import Tuple
import numpy as np
from scipy.stats import norm
from app.quant.validation import sanitize_series, sanitize_float


def calculate_volatility(returns: np.ndarray, annualization_factor: float = 252.0) -> float:
    """Calculate annualized standard deviation of returns with zero volatility check."""
    r = sanitize_series(returns)
    if len(r) < 2:
        return 0.0
    std = float(np.std(r, ddof=1))
    if std <= 1e-12:
        return 0.0
    vol = std * math.sqrt(annualization_factor)
    return sanitize_float(vol)


def calculate_sharpe_ratio(
    returns: np.ndarray,
    risk_free_rate: float = 0.045,
    annualization_factor: float = 252.0,
) -> float:
    """
    Calculate annualized Sharpe Ratio: (Rp - Rf) / sigma_p.
    Handles constant returns and zero volatility without returning NaN or Infinity.
    """
    r = sanitize_series(returns)
    if len(r) < 2:
        return 0.0
    vol = calculate_volatility(r, annualization_factor)
    if vol <= 1e-8:
        return 0.0

    mean_daily = float(np.mean(r))
    annual_return = mean_daily * annualization_factor
    excess_return = annual_return - risk_free_rate
    sharpe = excess_return / vol
    return sanitize_float(sharpe)


def calculate_downside_deviation(
    returns: np.ndarray,
    target_return: float = 0.0,
    annualization_factor: float = 252.0,
) -> float:
    """Calculate annualized downside deviation (semi-deviation below target return)."""
    r = sanitize_series(returns)
    if len(r) < 2:
        return 0.0
    daily_target = target_return / annualization_factor
    downside = np.minimum(0.0, r - daily_target)
    downside_var = float(np.mean(downside**2))
    if downside_var <= 1e-12:
        return 0.0
    downside_dev = math.sqrt(downside_var) * math.sqrt(annualization_factor)
    return sanitize_float(downside_dev)


def calculate_sortino_ratio(
    returns: np.ndarray,
    target_return: float = 0.0,
    risk_free_rate: float = 0.045,
    annualization_factor: float = 252.0,
) -> float:
    """Calculate annualized Sortino Ratio: (Rp - target_return) / downside_deviation."""
    r = sanitize_series(returns)
    if len(r) < 2:
        return 0.0
    downside_dev = calculate_downside_deviation(r, target_return, annualization_factor)
    if downside_dev <= 1e-8:
        return 0.0

    mean_daily = float(np.mean(r))
    annual_return = mean_daily * annualization_factor
    excess_return = annual_return - risk_free_rate
    sortino = excess_return / downside_dev
    return sanitize_float(sortino)


def calculate_historical_var(returns: np.ndarray, confidence: float = 0.95) -> float:
    """
    Empirical Value at Risk (Historical VaR).
    Returns positive percentage representing potential loss at the given confidence (e.g. 0.035 for 3.5% loss).
    """
    r = sanitize_series(returns)
    if len(r) < 5:
        return 0.0
    alpha = (1.0 - confidence) * 100.0
    var_percentile = float(np.percentile(r, alpha))
    # Loss is typically expressed as a positive number or negative threshold
    return sanitize_float(-var_percentile if var_percentile < 0 else 0.0)


def calculate_parametric_var(returns: np.ndarray, confidence: float = 0.95) -> float:
    """Parametric Gaussian Value at Risk (VaR = -(mu - z * sigma))."""
    r = sanitize_series(returns)
    if len(r) < 5:
        return 0.0
    mu = float(np.mean(r))
    sigma = float(np.std(r, ddof=1))
    if sigma <= 1e-12:
        return 0.0
    z = norm.ppf(confidence)
    var = -(mu - z * sigma)
    return sanitize_float(max(var, 0.0))


def calculate_cvar(returns: np.ndarray, confidence: float = 0.95) -> float:
    """
    Conditional Value at Risk (CVaR / Expected Shortfall).
    The expected loss conditional on the loss exceeding Historical VaR.
    """
    r = sanitize_series(returns)
    if len(r) < 5:
        return 0.0
    alpha = (1.0 - confidence) * 100.0
    var_threshold = float(np.percentile(r, alpha))
    tail_losses = r[r <= var_threshold]
    if len(tail_losses) == 0:
        return sanitize_float(-var_threshold if var_threshold < 0 else 0.0)
    cvar = float(-np.mean(tail_losses))
    return sanitize_float(max(cvar, 0.0))


def calculate_drawdown_series(values: np.ndarray) -> Tuple[np.ndarray, float]:
    """
    Calculate underwater drawdown series and maximum drawdown:
    drawdown_t = V_t / running_peak_t - 1.0.
    Returns (drawdown_curve, max_drawdown as positive fraction).
    """
    v = sanitize_series(values)
    if len(v) < 2:
        return np.array([0.0], dtype=np.float64), 0.0
    # Running maximum
    running_max = np.maximum.accumulate(v)
    running_max = np.where(running_max <= 0.0, 1e-6, running_max)
    drawdowns = (v / running_max) - 1.0
    # Invariant: drawdowns <= 0.0
    drawdowns = np.minimum(0.0, np.nan_to_num(drawdowns, nan=0.0, posinf=0.0, neginf=-1.0))
    max_dd = float(-np.min(drawdowns))
    return drawdowns, sanitize_float(max_dd)


def calculate_beta(portfolio_returns: np.ndarray, benchmark_returns: np.ndarray) -> float:
    """Calculate Beta against a benchmark: Beta = Cov(Rp, Rm) / Var(Rm)."""
    p = sanitize_series(portfolio_returns)
    b = sanitize_series(benchmark_returns)
    min_len = min(len(p), len(b))
    if min_len < 5:
        return 1.0  # Neutral default
    p = p[-min_len:]
    b = b[-min_len:]

    b_var = float(np.var(b, ddof=1))
    if b_var <= 1e-12:
        return 1.0
    cov_matrix = np.cov(p, b)
    cov = float(cov_matrix[0, 1])
    beta = cov / b_var
    return sanitize_float(beta, default=1.0)


def calculate_tracking_error(
    portfolio_returns: np.ndarray,
    benchmark_returns: np.ndarray,
    annualization_factor: float = 252.0,
) -> float:
    """Calculate Tracking Error: standard deviation of active returns."""
    p = sanitize_series(portfolio_returns)
    b = sanitize_series(benchmark_returns)
    min_len = min(len(p), len(b))
    if min_len < 5:
        return 0.0
    active_returns = p[-min_len:] - b[-min_len:]
    te = float(np.std(active_returns, ddof=1)) * math.sqrt(annualization_factor)
    return sanitize_float(te)
