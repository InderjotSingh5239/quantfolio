import numpy as np
from app.quant.validation import sanitize_series, sanitize_float


def calculate_simple_returns(prices: np.ndarray) -> np.ndarray:
    """Calculate simple discrete returns: R_t = P_t / P_{t-1} - 1."""
    p = sanitize_series(prices)
    if len(p) < 2:
        return np.array([], dtype=np.float64)
    # Prevent division by zero
    valid_denom = p[:-1] != 0.0
    if not np.all(valid_denom):
        p = np.where(p == 0.0, 1e-6, p)
    returns = (p[1:] / p[:-1]) - 1.0
    return np.nan_to_num(returns, nan=0.0, posinf=0.0, neginf=0.0)


def calculate_log_returns(prices: np.ndarray) -> np.ndarray:
    """Calculate continuous log returns: r_t = ln(P_t / P_{t-1})."""
    p = sanitize_series(prices)
    if len(p) < 2:
        return np.array([], dtype=np.float64)
    p = np.where(p <= 0.0, 1e-6, p)
    log_returns = np.log(p[1:] / p[:-1])
    return np.nan_to_num(log_returns, nan=0.0, posinf=0.0, neginf=0.0)


def calculate_cumulative_returns(returns: np.ndarray) -> np.ndarray:
    """Calculate cumulative compounded return series: prod(1 + R_t) - 1."""
    r = sanitize_series(returns)
    if len(r) == 0:
        return np.array([0.0], dtype=np.float64)
    cum = np.cumprod(1.0 + r) - 1.0
    return np.nan_to_num(cum, nan=0.0, posinf=0.0, neginf=0.0)


def calculate_cagr(start_val: float, end_val: float, days: float) -> float:
    """Calculate Compound Annual Growth Rate (CAGR)."""
    s = sanitize_float(start_val)
    e = sanitize_float(end_val)
    d = sanitize_float(days)
    if s <= 0.0 or e <= 0.0 or d < 7:  # Insufficient history check
        return 0.0
    years = d / 365.25
    if years <= 0.0:
        return 0.0
    try:
        cagr = (e / s) ** (1.0 / years) - 1.0
        return sanitize_float(cagr)
    except (ZeroDivisionError, OverflowError):
        return 0.0


def calculate_rolling_returns(returns: np.ndarray, window: int = 30) -> np.ndarray:
    """Calculate rolling window cumulative returns."""
    r = sanitize_series(returns)
    n = len(r)
    if n < window or window <= 0:
        return np.zeros(max(n, 0), dtype=np.float64)
    
    growth = 1.0 + r
    rolling = np.zeros(n, dtype=np.float64)
    # First window - 1 entries are partial or 0
    cum = np.cumprod(growth[:window])
    rolling[window - 1] = cum[-1] - 1.0

    for i in range(window, n):
        w_growth = growth[i - window + 1 : i + 1]
        rolling[i] = np.prod(w_growth) - 1.0

    return np.nan_to_num(rolling, nan=0.0, posinf=0.0, neginf=0.0)
