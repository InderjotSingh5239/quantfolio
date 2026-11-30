import numpy as np
import pytest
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
from app.quant.covariance import calculate_regularized_covariance
from app.quant.portfolio import calculate_health_score, calculate_hhi


def test_volatility_normal_and_zero():
    # Constant returns: volatility must be 0.0 without crash
    zeros = np.full(50, 0.01)
    assert calculate_volatility(zeros) == 0.0

    # Normal series
    daily_rets = np.array([0.01, -0.01, 0.02, -0.02, 0.015, -0.005])
    vol = calculate_volatility(daily_rets, annualization_factor=252.0)
    assert vol > 0.0
    assert np.isfinite(vol)


def test_sharpe_ratio_finite():
    # Constant returns should return 0.0, never NaN or Inf
    zeros = np.full(50, 0.01)
    assert calculate_sharpe_ratio(zeros) == 0.0

    # Normal returns
    rets = np.random.normal(0.001, 0.01, 252)
    sharpe = calculate_sharpe_ratio(rets, risk_free_rate=0.045)
    assert np.isfinite(sharpe)


def test_sortino_ratio():
    rets = np.random.normal(0.001, 0.015, 252)
    sortino = calculate_sortino_ratio(rets, target_return=0.0, risk_free_rate=0.045)
    assert np.isfinite(sortino)

    # Empty or zero downside
    positive_only = np.full(50, 0.02)
    assert calculate_sortino_ratio(positive_only) == 0.0


def test_historical_and_parametric_var():
    rets = np.random.normal(0.0, 0.02, 500)
    h_var = calculate_historical_var(rets, confidence=0.95)
    p_var = calculate_parametric_var(rets, confidence=0.95)
    c_var = calculate_cvar(rets, confidence=0.95)

    assert h_var >= 0.0
    assert p_var >= 0.0
    assert c_var >= h_var  # CVaR (Expected Shortfall) is at least as large as VaR


def test_drawdown_series():
    # Path: 100 -> 120 -> 90 -> 110
    values = np.array([100.0, 120.0, 90.0, 110.0])
    dd_curve, max_dd = calculate_drawdown_series(values)

    # Invariant: dd_curve must be <= 0.0
    assert np.all(dd_curve <= 0.0)
    # Peak is 120, valley is 90 -> drawdown = (90 - 120) / 120 = -0.25 (25% max drawdown)
    assert pytest.approx(max_dd, 1e-4) == 0.25
    assert pytest.approx(dd_curve[2], 1e-4) == -0.25


def test_beta_and_tracking_error():
    bm_rets = np.random.normal(0.0005, 0.01, 200)
    # Portfolio is 1.5x benchmark + noise
    port_rets = 1.5 * bm_rets + np.random.normal(0.0, 0.002, 200)

    beta = calculate_beta(port_rets, bm_rets)
    assert pytest.approx(beta, rel=0.15) == 1.5

    te = calculate_tracking_error(port_rets, bm_rets)
    assert te > 0.0
    assert np.isfinite(te)


def test_covariance_regularization():
    # Construct singular 3x3 matrix (columns identical)
    col = np.random.normal(0.0, 0.01, 100)
    singular_mat = np.column_stack([col, col, col])

    cov_reg = calculate_regularized_covariance(singular_mat, lambda_reg=1e-6)
    assert cov_reg.shape == (3, 3)
    # Positive semi-definite check: all eigenvalues >= 0
    eigenvals = np.linalg.eigvalsh(cov_reg)
    assert np.all(eigenvals >= 0.0)


def test_portfolio_health_score():
    health = calculate_health_score(
        weights=[0.25, 0.25, 0.25, 0.25],
        volatility=0.15,
        max_drawdown=0.12,
        sharpe_ratio=1.5,
        cagr=0.18,
    )
    assert 0.0 <= health["overall_score"] <= 100.0
    assert health["rating"] in ("EXCELLENT", "GOOD", "MODERATE", "VULNERABLE", "CRITICAL")
    assert "components" in health
    assert "hhi" in health["metrics_summary"]
