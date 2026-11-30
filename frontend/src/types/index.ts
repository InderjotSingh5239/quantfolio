/** Matches backend PortfolioResponse (list/create). */
export interface Portfolio {
  id: string;
  user_id: string;
  name: string;
  base_currency: string;
  description?: string | null;
  cash: number;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

/** Nested valuation object from GET /portfolios/{id} (PortfolioSummaryResponse.portfolio). */
export interface PortfolioValuation {
  id: string;
  name: string;
  base_currency: string;
  description?: string | null;
  cash: number;
  total_value: number;
  invested_capital: number;
  total_cost_basis: number;
  unrealized_pnl: number;
  unrealized_pnl_percent: number;
  created_at: string;
}

export interface Holding {
  id: string;
  asset_id: string;
  symbol: string;
  name: string;
  asset_type: "STOCK" | "ETF" | "CRYPTO";
  exchange: string;
  quantity: number;
  average_cost: number;
  current_price: number;
  current_value: number;
  unrealized_pnl: number;
  unrealized_pnl_percent: number;
  weight: number;
  updated_at: string;
}

export interface Transaction {
  id: string;
  portfolio_id: string;
  asset_id?: string;
  symbol?: string;
  type: "BUY" | "SELL" | "DEPOSIT" | "WITHDRAWAL" | "DIVIDEND";
  quantity: number;
  price: number;
  fees: number;
  currency: string;
  timestamp: string;
  notes?: string;
}

export interface PerformanceSummary {
  current_value: number;
  total_return_percent: number;
  cagr: number;
  beta: number;
  tracking_error: number;
  benchmark: string;
}

export interface EquityCurvePoint {
  date: string;
  value: number;
  return: number;
}

export interface PerformanceData {
  summary: PerformanceSummary;
  equity_curve: EquityCurvePoint[];
  benchmark_curve: { date: string; return: number }[];
}

export interface RiskMetrics {
  volatility: number;
  sharpe_ratio: number;
  sortino_ratio: number;
  max_drawdown: number;
  historical_var_95: number;
  historical_var_99: number;
  parametric_var_95: number;
  cvar_expected_shortfall_95: number;
  cvar_expected_shortfall_99: number;
  risk_free_rate: number;
}

export interface HealthScore {
  overall_score: number;
  rating: "EXCELLENT" | "GOOD" | "MODERATE" | "VULNERABLE" | "CRITICAL";
  components: {
    diversification: number;
    concentration: number;
    risk: number;
    performance: number;
  };
  metrics_summary: {
    hhi: number;
    max_weight: number;
    volatility: number;
    max_drawdown: number;
    sharpe_ratio: number;
  };
  disclaimer: string;
}

export interface DrawdownData {
  max_drawdown: number;
  current_drawdown: number;
  series: { date: string; drawdown: number }[];
}

export interface AllocationData {
  by_asset: { symbol: string; name: string; asset_type: string; value: number; weight: number }[];
  by_type: { type: string; value: number; weight: number }[];
  concentration: {
    hhi: number;
    top_5_concentration_percent: number;
    max_single_weight_percent: number;
  };
}

export interface EfficientFrontierPoint {
  expected_return: number;
  expected_volatility: number;
  sharpe_ratio: number;
  weights: number[];
}

export interface RebalanceTrade {
  symbol: string;
  current_weight: number;
  target_weight: number;
  weight_difference: number;
  action: "BUY" | "SELL" | "HOLD";
  suggested_amount: number;
  estimated_shares: number;
  current_price: number;
}

export interface OptimizationResult {
  method: string;
  status: string;
  expected_annual_return: number;
  expected_annual_volatility: number;
  sharpe_ratio: number;
  allocations: { symbol: string; weight: number }[];
  rebalancing_suggestions: RebalanceTrade[];
  efficient_frontier: EfficientFrontierPoint[];
  disclaimer: string;
}

export interface MonteCarloResult {
  simulation: {
    parameters: {
      initial_value: number;
      horizon_days: number;
      num_simulations: number;
      target_value?: number;
    };
    summary: {
      expected_terminal_value: number;
      median_terminal_value: number;
      worst_5th_percentile: number;
      best_95th_percentile: number;
      probability_of_loss: number;
      probability_of_target?: number;
    };
    fan_chart: {
      days: number[];
      percentile_5: number[];
      percentile_25: number[];
      percentile_50: number[];
      percentile_75: number[];
      percentile_95: number[];
    };
    distribution: { bin_start: number; bin_end: number; count: number }[];
  };
  stress_testing: {
    scenario: string;
    description: string;
    current_value: number;
    stressed_value: number;
    loss_amount: number;
    loss_percentage: number;
  }[];
}

export interface AssetSearchItem {
  symbol: string;
  name: string;
  asset_type: string;
  exchange: string;
  currency: string;
  provider: string;
}

export interface AssetQuote {
  symbol: string;
  price: number;
  change_24h: number;
  change_24h_percent: number;
  volume_24h: number;
  high_24h: number;
  low_24h: number;
  timestamp: string;
  currency: string;
  provider: string;
  is_stale: boolean;
  source?: "live" | "cached" | "sandbox" | "degraded";
}

export interface JobStatusPayload {
  job_id: string;
  type: string;
  status: "QUEUED" | "RUNNING" | "COMPLETED" | "FAILED" | "CANCELLED";
  progress: number;
  result?: Record<string, unknown> | null;
  error_message?: string | null;
  created_at: string;
  completed_at?: string | null;
}

export interface Alert {
  id: string;
  portfolio_id: string;
  type: string;
  threshold: number;
  enabled: boolean;
  last_triggered_at?: string | null;
  created_at: string;
}

export interface AuthUser {
  id: string;
  email: string;
  email_verified: boolean;
  created_at: string;
}

export interface TokenPair {
  access_token: string;
  refresh_token: string;
  token_type: string;
  email_verified: boolean;
}

export type DataSource = "live" | "cached" | "sandbox" | "degraded" | "error";
