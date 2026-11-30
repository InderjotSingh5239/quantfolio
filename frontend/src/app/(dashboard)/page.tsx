"use client";

import React, { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import {
  TrendingUp,
  TrendingDown,
  DollarSign,
  Activity,
  ShieldAlert,
  Wallet,
  Zap,
} from "lucide-react";
import { portfolioService } from "@/services/portfolio";
import { analyticsService } from "@/services/analytics";
import { formatCurrency, formatPercent } from "@/lib/utils";
import { EquityCurveChart } from "@/components/charts/EquityCurveChart";
import { AllocationDonutChart } from "@/components/charts/AllocationDonutChart";
import { HealthScoreWidget } from "@/components/portfolio/HealthScoreWidget";
import { HoldingsTable } from "@/components/portfolio/HoldingsTable";

import { usePortfolio } from "@/context/PortfolioContext";

export default function OverviewDashboard() {
  const { selectedPortfolioId: portfolioId, refetchPortfolios } = usePortfolio();
  const [benchmark, setBenchmark] = useState("SPY");
  const [newName, setNewName] = useState("My Portfolio");
  const [creating, setCreating] = useState(false);

  // Fetch portfolio summary
  const { data: summary, refetch: refetchSummary } = useQuery({
    queryKey: ["portfolio-summary", portfolioId],
    queryFn: () => (portfolioId ? portfolioService.getPortfolio(portfolioId) : null),
    enabled: !!portfolioId,
  });

  // Fetch performance curve
  const { data: performance } = useQuery({
    queryKey: ["performance", portfolioId, benchmark],
    queryFn: () => (portfolioId ? analyticsService.getPerformance(portfolioId, benchmark, 180) : null),
    enabled: !!portfolioId,
  });

  // Fetch risk metrics
  const { data: riskData } = useQuery({
    queryKey: ["risk-metrics", portfolioId],
    queryFn: () => (portfolioId ? analyticsService.getRiskMetrics(portfolioId) : null),
    enabled: !!portfolioId,
  });

  // Fetch health score
  const { data: healthScore } = useQuery({
    queryKey: ["health-score", portfolioId],
    queryFn: () => (portfolioId ? analyticsService.getHealthScore(portfolioId) : null),
    enabled: !!portfolioId,
  });

  const p = summary?.portfolio;
  const holdings = summary?.holdings || [];
  const metrics = riskData?.metrics;
  const isProfitable = (p?.unrealized_pnl || 0) >= 0;

  // Prepare allocation data for donut
  const allocationData = holdings.map((h) => ({
    symbol: h.symbol,
    value: h.current_value,
    weight: h.weight * 100,
  }));
  if (p && p.cash > 0) {
    allocationData.push({
      symbol: "Cash",
      value: p.cash,
      weight: p.total_value > 0 ? (p.cash / p.total_value) * 100 : 0,
    });
  }

  if (!portfolioId) {
    return (
      <div className="bg-card border border-border rounded-xl p-6 space-y-3 max-w-md">
        <h2 className="text-base font-bold text-slate-100">No portfolio yet</h2>
        <p className="text-xs text-slate-400">Create a book to start recording trades. Nothing is seeded automatically.</p>
        <input
          value={newName}
          onChange={(e) => setNewName(e.target.value)}
          className="w-full bg-slate-900 text-sm text-slate-200 px-3 py-2 rounded-lg border border-border"
        />
        <button
          type="button"
          disabled={creating || !newName.trim()}
          onClick={async () => {
            setCreating(true);
            try {
              await portfolioService.createPortfolio({ name: newName.trim() });
              await refetchPortfolios();
            } finally {
              setCreating(false);
            }
          }}
          className="px-3 py-2 rounded-lg bg-primary text-white text-xs font-semibold disabled:opacity-60"
        >
          {creating ? "Creating..." : "Create portfolio"}
        </button>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Top Metric Cards Grid */}
      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4">
        {/* Total Value */}
        <div className="bg-card border border-border rounded-xl p-4 shadow-sm">
          <div className="flex items-center justify-between text-slate-400 text-xs mb-1 font-medium">
            <span>Portfolio Value</span>
            <DollarSign className="w-3.5 h-3.5 text-primary" />
          </div>
          <div className="text-xl font-bold text-white tracking-tight font-mono">
            {formatCurrency(p?.total_value || 0)}
          </div>
          <div className="text-[11px] text-slate-500 mt-1">Live market equity</div>
        </div>

        {/* Total Return */}
        <div className="bg-card border border-border rounded-xl p-4 shadow-sm">
          <div className="flex items-center justify-between text-slate-400 text-xs mb-1 font-medium">
            <span>Unrealized P&L</span>
            {isProfitable ? (
              <TrendingUp className="w-3.5 h-3.5 text-emerald-400" />
            ) : (
              <TrendingDown className="w-3.5 h-3.5 text-rose-400" />
            )}
          </div>
          <div className={`text-xl font-bold tracking-tight font-mono ${
            isProfitable ? "text-emerald-400" : "text-rose-400"
          }`}>
            {formatCurrency(p?.unrealized_pnl || 0)}
          </div>
          <div className={`text-[11px] font-semibold mt-1 ${
            isProfitable ? "text-emerald-500" : "text-rose-500"
          }`}>
            {formatPercent(p?.unrealized_pnl_percent || 0)}
          </div>
        </div>

        {/* Sharpe Ratio */}
        <div className="bg-card border border-border rounded-xl p-4 shadow-sm">
          <div className="flex items-center justify-between text-slate-400 text-xs mb-1 font-medium">
            <span>Sharpe Ratio</span>
            <Activity className="w-3.5 h-3.5 text-primary" />
          </div>
          <div className="text-xl font-bold text-white tracking-tight font-mono">
            {metrics?.sharpe_ratio != null ? metrics.sharpe_ratio.toFixed(2) : "—"}
          </div>
          <div className="text-[11px] text-slate-500 mt-1">Rf: 4.5% annual</div>
        </div>

        {/* Annualized Volatility */}
        <div className="bg-card border border-border rounded-xl p-4 shadow-sm">
          <div className="flex items-center justify-between text-slate-400 text-xs mb-1 font-medium">
            <span>Volatility</span>
            <Activity className="w-3.5 h-3.5 text-amber-400" />
          </div>
          <div className="text-xl font-bold text-white tracking-tight font-mono">
            {metrics?.volatility != null ? `${metrics.volatility.toFixed(1)}%` : "—"}
          </div>
          <div className="text-[11px] text-slate-500 mt-1">Annualized risk</div>
        </div>

        {/* Max Drawdown */}
        <div className="bg-card border border-border rounded-xl p-4 shadow-sm">
          <div className="flex items-center justify-between text-slate-400 text-xs mb-1 font-medium">
            <span>Max Drawdown</span>
            <ShieldAlert className="w-3.5 h-3.5 text-rose-400" />
          </div>
          <div className="text-xl font-bold text-rose-400 tracking-tight font-mono">
            {metrics?.max_drawdown != null ? `-${metrics.max_drawdown.toFixed(1)}%` : "—"}
          </div>
          <div className="text-[11px] text-slate-500 mt-1">Peak-to-trough</div>
        </div>

        {/* Cash Balance */}
        <div className="bg-card border border-border rounded-xl p-4 shadow-sm">
          <div className="flex items-center justify-between text-slate-400 text-xs mb-1 font-medium">
            <span>Available Cash</span>
            <Wallet className="w-3.5 h-3.5 text-emerald-400" />
          </div>
          <div className="text-xl font-bold text-slate-200 tracking-tight font-mono">
            {formatCurrency(p?.cash || 0)}
          </div>
          <div className="text-[11px] text-slate-500 mt-1">
            {p && p.total_value > 0 ? `${((p.cash / p.total_value) * 100).toFixed(1)}% weight` : "0%"}
          </div>
        </div>
      </div>

      {/* Main Charts Section */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Equity Curve & Benchmark (2 cols) */}
        <div className="lg:col-span-2 bg-card border border-border rounded-xl p-5 shadow-sm space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-base font-bold text-slate-100">Cumulative Performance</h2>
              <p className="text-xs text-slate-400">Total portfolio equity vs market benchmark</p>
            </div>
            {/* Benchmark Toggle */}
            <div className="flex items-center gap-1 bg-slate-900 p-1 rounded-lg border border-border text-xs">
              {["SPY", "QQQ", "BTC"].map((b) => (
                <button
                  key={b}
                  onClick={() => setBenchmark(b)}
                  className={`px-2.5 py-1 rounded font-semibold transition ${
                    benchmark === b ? "bg-primary text-white" : "text-slate-400 hover:text-slate-200"
                  }`}
                >
                  {b}
                </button>
              ))}
            </div>
          </div>

          <EquityCurveChart
            data={performance?.equity_curve || []}
            benchmarkData={performance?.benchmark_curve || []}
            benchmarkSymbol={benchmark}
          />
        </div>

        {/* Health Score Widget (1 col) */}
        <HealthScoreWidget scoreData={healthScore} />
      </div>

      {/* Allocation and Holdings Section */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Allocation Donut */}
        <div className="bg-card border border-border rounded-xl p-5 shadow-sm space-y-3">
          <h2 className="text-base font-bold text-slate-100">Asset Allocation</h2>
          <p className="text-xs text-slate-400">Portfolio capital weighting breakdown</p>
          <AllocationDonutChart data={allocationData} />
        </div>

        {/* Holdings Table (2 cols) */}
        <div className="lg:col-span-2 space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-bold text-slate-100">Active Positions ({holdings.length})</h2>
          </div>
          <HoldingsTable holdings={holdings} />
        </div>
      </div>
    </div>
  );
}
