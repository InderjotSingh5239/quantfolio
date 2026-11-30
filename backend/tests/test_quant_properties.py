import math
import numpy as np
from hypothesis import given, strategies as st, settings
from app.quant.risk import (
    calculate_drawdown_series,
    calculate_volatility,
    calculate_sharpe_ratio,
)
from app.quant.optimization import optimize_portfolio
from app.quant.portfolio import calculate_hhi


@settings(max_examples=100, deadline=None)
@given(st.lists(st.floats(min_value=0.01, max_value=1e6, allow_nan=False, allow_infinity=False), min_size=2, max_size=100))
def test_drawdown_invariants(values):
    val_arr = np.array(values, dtype=np.float64)
    dd_curve, max_dd = calculate_drawdown_series(val_arr)

    # Invariant 1: Underwater drawdown is always non-positive (<= 0.0)
    assert np.all(dd_curve <= 0.0)
    # Invariant 2: For non-negative prices, drawdown is bounded below by -1.0 (-100%)
    assert np.all(dd_curve >= -1.0)
    # Invariant 3: Max drawdown is non-negative and <= 1.0
    assert 0.0 <= max_dd <= 1.0
    # Invariant 4: No NaNs or Infinities
    assert np.all(np.isfinite(dd_curve))
    assert not math.isnan(max_dd) and not math.isinf(max_dd)


@settings(max_examples=100, deadline=None)
@given(st.lists(st.floats(min_value=-0.50, max_value=0.50, allow_nan=False, allow_infinity=False), min_size=5, max_size=100))
def test_sharpe_and_volatility_finite(returns):
    r_arr = np.array(returns, dtype=np.float64)
    vol = calculate_volatility(r_arr)
    sharpe = calculate_sharpe_ratio(r_arr, risk_free_rate=0.045)

    assert vol >= 0.0
    assert np.isfinite(vol)
    assert np.isfinite(sharpe)


@settings(max_examples=30, deadline=None)
@given(
    st.integers(min_value=2, max_value=4),
)
def test_optimization_weights_sum_to_one(num_assets):
    # Construct synthetic expected returns and valid positive definite covariance
    mu = np.linspace(0.05, 0.20, num_assets)
    A = np.random.normal(0, 1, size=(num_assets, num_assets))
    cov = (A @ A.T) * 0.05 + np.eye(num_assets) * 0.02

    res = optimize_portfolio(mu, cov, method="min_variance")
    weights = np.array(res["weights"])

    # Invariant 1: Weights must approximately sum to 1.0
    assert abs(np.sum(weights) - 1.0) < 1e-2
    # Invariant 2: Long-only weights must be non-negative
    assert np.all(weights >= -1e-4)


@settings(max_examples=50, deadline=None)
@given(st.lists(st.floats(min_value=0.01, max_value=1.0, allow_nan=False, allow_infinity=False), min_size=1, max_size=20))
def test_hhi_bounds(weights):
    hhi = calculate_hhi(np.array(weights))
    # Invariant: HHI is bounded between 1/N and 1.0
    assert 0.0 < hhi <= 1.0001
    assert np.isfinite(hhi)
