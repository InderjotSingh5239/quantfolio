"use client";

import React, { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Activity, ShieldAlert, TrendingUp, Info } from "lucide-react";
import { analyticsService } from "@/services/analytics";
import { formatPercent } from "@/lib/utils";
import { DrawdownChart } from "@/components/charts/DrawdownChart";
import { CorrelationHeatmap } from "@/components/charts/CorrelationHeatmap";
import { usePortfolio } from "@/context/PortfolioContext";

export default function AnalyticsPage() {
  const { selectedPortfolioId: portfolioId } = usePortfolio();
  const { data: riskData } = useQuery({
    queryKey: ["risk-metrics", portfolioId],
    queryFn: () => (portfolioId ? analyticsService.getRiskMetrics(portfolioId) : null),
    enabled: !!portfolioId,
  });

  const { data: drawdownData } = useQuery({
    queryKey: ["drawdown", portfolioId],
    queryFn: () => (portfolioId ? analyticsService.getDrawdown(portfolioId) : null),
    enabled: !!portfolioId,
  });

  const { data: correlationData } = useQuery({
    queryKey: ["correlation", portfolioId],
    queryFn: () => (portfolioId ? analyticsService.getCorrelation(portfolioId) : null),
    enabled: !!portfolioId,
  });

  const { data: performanceData } = useQuery({
    queryKey: ["performance", portfolioId],
    queryFn: () => (portfolioId ? analyticsService.getPerformance(portfolioId, "SPY", 365) : null),
    enabled: !!portfolioId,
  });

  const m = riskData?.metrics;
  const pSummary = performanceData?.summary;

  const metricCards = [
    {
      title: "Sharpe Ratio",
      value: m?.sharpe_ratio != null ? m.sharpe_ratio.toFixed(2) : "—",
      tooltip: "Annualized excess return per unit of total risk: (Rp - Rf) / sigma_p.",
      badge: "Risk-Adjusted",
    },
    {
      title: "Sortino Ratio",
      value: m?.sortino_ratio != null ? m.sortino_ratio.toFixed(2) : "—",
      tooltip: "Excess return penalized only by downside volatility (semi-deviation).",
      badge: "Downside Risk",
    },
    {
      title: "Annualized Volatility",
      value: m?.volatility != null ? `${m.volatility.toFixed(2)}%` : "—",
      tooltip: "Standard deviation of daily returns annualized by sqrt(252).",
      badge: "Dispersion",
    },
    {
      title: "Maximum Drawdown",
      value: m?.max_drawdown != null ? `-${m.max_drawdown.toFixed(2)}%` : "—",
      tooltip: "Largest peak-to-trough equity decline observed in the period.",
      badge: "Capital Preservation",
    },
    {
      title: "Historical VaR (95%)",
      value: m?.historical_var_95 != null ? `-${m.historical_var_95.toFixed(2)}%` : "—",
      tooltip: "Maximum daily expected loss at 95% statistical confidence level.",
      badge: "Value at Risk",
    },
    {
      title: "CVaR / Expected Shortfall",
      value: m?.cvar_expected_shortfall_95 != null ? `-${m.cvar_expected_shortfall_95.toFixed(2)}%` : "—",
      tooltip: "Expected average loss conditional on exceeding the 95% VaR threshold.",
      badge: "Tail Risk",
    },
    {
      title: "Benchmark Beta (SPY)",
      value: pSummary?.beta != null ? pSummary.beta.toFixed(2) : "—",
      tooltip: "Systematic market sensitivity relative to the S&P 500 benchmark: Cov(Rp, Rm) / Var(Rm).",
      badge: "Sensitivity",
    },
    {
      title: "Tracking Error",
      value: pSummary?.tracking_error != null ? `${pSummary.tracking_error.toFixed(2)}%` : "—",
      tooltip: "Annualized standard deviation of excess active returns relative to benchmark.",
      badge: "Active Risk",
    },
    {
      title: "CAGR (Annualized)",
      value: pSummary?.cagr != null ? `${pSummary.cagr.toFixed(2)}%` : "—",
      tooltip: "Compound Annual Growth Rate over the evaluation horizon.",
      badge: "Growth",
    },
  ];

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-white tracking-tight">Quantitative Risk Studio</h1>
        <p className="text-xs text-slate-400 mt-0.5">
          Advanced statistical metrics, tail-risk estimations, underwater drawdown curves, and cross-asset correlation.
        </p>
      </div>

      {/* Metric Cards Grid */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {metricCards.map((item) => (
          <div key={item.title} className="bg-card border border-border rounded-xl p-4 shadow-sm relative group">
            <div className="flex items-center justify-between text-xs text-slate-400 mb-2">
              <span className="font-semibold text-slate-200">{item.title}</span>
              <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-slate-800 text-primary border border-primary/20">
                {item.badge}
              </span>
            </div>
            <div className="text-2xl font-bold text-white font-mono">{item.value}</div>
            <div className="flex items-start gap-1.5 mt-2 text-[11px] text-slate-400 leading-tight">
              <Info className="w-3.5 h-3.5 text-slate-500 shrink-0 mt-0.5" />
              <span>{item.tooltip}</span>
            </div>
          </div>
        ))}
      </div>

      {/* Drawdown Underwater Curve Section */}
      <div className="bg-card border border-border rounded-xl p-5 shadow-sm space-y-3">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-base font-bold text-slate-100">Underwater Drawdown Profile</h2>
            <p className="text-xs text-slate-400">Historical peak-to-trough decline analysis</p>
          </div>
          <div className="text-right">
            <div className="text-xs text-slate-400">Peak Decline</div>
            <div className="text-sm font-bold text-rose-400 font-mono">
              -{drawdownData?.max_drawdown ? `${drawdownData.max_drawdown.toFixed(2)}%` : "0.00%"}
            </div>
          </div>
        </div>
        <DrawdownChart data={drawdownData?.series || []} />
      </div>

      {/* Correlation Heatmap Section */}
      <div className="bg-card border border-border rounded-xl p-5 shadow-sm space-y-3">
        <div>
          <h2 className="text-base font-bold text-slate-100">Cross-Asset Correlation Matrix</h2>
          <p className="text-xs text-slate-400">
            Pairwise Pearson return correlations (Values near -1 offer strong diversification benefits)
          </p>
        </div>
        <CorrelationHeatmap
          symbols={correlationData?.symbols || []}
          matrix={correlationData?.matrix || []}
        />
      </div>
    </div>
  );
}
