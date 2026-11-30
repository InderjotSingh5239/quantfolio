import numpy as np
import pytest
from app.quant.returns import (
    calculate_simple_returns,
    calculate_log_returns,
    calculate_cumulative_returns,
    calculate_cagr,
    calculate_rolling_returns,
)


def test_simple_returns_normal():
    prices = np.array([100.0, 110.0, 121.0, 108.9])
    returns = calculate_simple_returns(prices)
    assert len(returns) == 3
    assert pytest.approx(returns[0], 1e-4) == 0.10
    assert pytest.approx(returns[1], 1e-4) == 0.10
    assert pytest.approx(returns[2], 1e-4) == -0.10


def test_simple_returns_edge_cases():
    # Empty prices
    assert len(calculate_simple_returns(np.array([]))) == 0
    # Single observation
    assert len(calculate_simple_returns(np.array([100.0]))) == 0
    # Constant prices
    const_ret = calculate_simple_returns(np.array([100.0, 100.0, 100.0]))
    assert np.all(const_ret == 0.0)
    # Zero prices handled without crash or inf
    zero_ret = calculate_simple_returns(np.array([100.0, 0.0, 50.0]))
    assert np.all(np.isfinite(zero_ret))


def test_log_returns_normal():
    prices = np.array([100.0, 110.517, 100.0])
    log_ret = calculate_log_returns(prices)
    assert len(log_ret) == 2
    assert pytest.approx(log_ret[0], 1e-3) == 0.10
    assert pytest.approx(log_ret[1], 1e-3) == -0.10


def test_cumulative_returns():
    returns = np.array([0.10, -0.05, 0.20])
    cum = calculate_cumulative_returns(returns)
    assert len(cum) == 3
    expected = (1 + 0.10) * (1 - 0.05) * (1 + 0.20) - 1.0
    assert pytest.approx(cum[-1], 1e-4) == expected


def test_cagr_calculation():
    # Double in 365.25 days = 100% CAGR
    cagr = calculate_cagr(100.0, 200.0, 365.25)
    assert pytest.approx(cagr, 1e-3) == 1.0

    # Zero or negative inputs
    assert calculate_cagr(0.0, 100.0, 365) == 0.0
    assert calculate_cagr(100.0, 0.0, 365) == 0.0
    assert calculate_cagr(100.0, 110.0, 3) == 0.0  # Insufficient duration (<7 days)


def test_rolling_returns():
    returns = np.full(60, 0.01)  # 1% each day
    rolling = calculate_rolling_returns(returns, window=30)
    assert len(rolling) == 60
    assert np.all(np.isfinite(rolling))
    assert pytest.approx(rolling[-1], 1e-3) == (1.01**30) - 1.0
