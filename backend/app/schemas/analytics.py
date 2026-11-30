from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field


class PerformanceSummary(BaseModel):
    current_value: float
    total_return_percent: float
    cagr: float
    beta: float
    tracking_error: float
    benchmark: str


class EquityCurvePoint(BaseModel):
    date: str
    value: float
    return_pct: Optional[float] = Field(default=0.0, alias="return")


class PerformanceResponse(BaseModel):
    summary: PerformanceSummary
    equity_curve: List[Dict[str, Any]]
    benchmark_curve: List[Dict[str, Any]]


class RiskMetricsResponse(BaseModel):
    metrics: Optional[Dict[str, Any]] = None
    parameters: Dict[str, Any]


class DrawdownResponse(BaseModel):
    max_drawdown: float
    current_drawdown: float
    series: List[Dict[str, Any]]


class HealthScoreResponse(BaseModel):
    overall_score: float
    rating: str
    components: Dict[str, float]
    metrics_summary: Dict[str, float]
    disclaimer: str


class OptimizationRequest(BaseModel):
    portfolio_id: Optional[str] = None
    symbols: Optional[List[str]] = None
    method: str = Field(default="max_sharpe", description="'max_sharpe', 'min_variance', 'target_return', or 'risk_parity'")
    target_return: Optional[float] = None
    min_weight: float = Field(default=0.0, ge=0.0, le=1.0)
    max_weight: float = Field(default=1.0, ge=0.0, le=1.0)
    lookback_days: int = Field(default=252, ge=30, le=1825)


class SimulationRequest(BaseModel):
    portfolio_id: str
    horizon_days: int = Field(default=90, ge=10, le=365)
    num_simulations: int = Field(default=5000, ge=500, le=10000)
    target_value: Optional[float] = None
