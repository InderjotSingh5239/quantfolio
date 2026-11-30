"use client";

import React, { useState } from "react";
import { Sliders, CheckCircle2, ArrowRight, Play, AlertCircle, RefreshCw } from "lucide-react";
import { optimizationService } from "@/services/optimization";
import { formatCurrency, formatPercent } from "@/lib/utils";
import { EfficientFrontierChart } from "@/components/charts/EfficientFrontierChart";
import { OptimizationResult } from "@/types";
import { usePortfolio } from "@/context/PortfolioContext";

export default function OptimizerPage() {
  const { selectedPortfolioId: portfolioId } = usePortfolio();
  const [method, setMethod] = useState("max_sharpe");
  const [minWeight, setMinWeight] = useState("0");
  const [maxWeight, setMaxWeight] = useState("40");
  const [targetReturn, setTargetReturn] = useState("15");
  const [lookbackDays, setLookbackDays] = useState("252");

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<OptimizationResult | null>(null);

  const handleRunOptimization = async () => {
    if (!portfolioId) return;
    setError(null);
    setLoading(true);

    try {
      const optResult = await optimizationService.runOptimization({
        portfolio_id: portfolioId,
        method,
        min_weight: parseFloat(minWeight) / 100,
        max_weight: parseFloat(maxWeight) / 100,
        target_return: method === "target_return" ? parseFloat(targetReturn) / 100 : undefined,
        lookback_days: parseInt(lookbackDays),
      });
      setResult(optResult);
    } catch (err: any) {
      setError(err.message || "Optimization could not be completed.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Page Header */}
      <div>
        <h1 className="text-2xl font-bold text-white tracking-tight">Markowitz Portfolio Optimizer</h1>
        <p className="text-xs text-slate-400 mt-0.5">
          Convex mathematical optimization powered by CVXPY with custom boundary constraints and rebalancing recommendations.
        </p>
      </div>

      {/* Control Panel Card */}
      <div className="bg-card border border-border rounded-xl p-5 shadow-sm space-y-4">
        <div className="flex items-center gap-2 text-sm font-bold text-slate-200 border-b border-border/60 pb-3">
          <Sliders className="w-4 h-4 text-primary" />
          <span>Optimizer Parameters & Constraints</span>
        </div>

        {error && (
          <div className="p-3 bg-rose-500/10 border border-rose-500/20 rounded-lg text-rose-400 text-xs flex items-start gap-2">
            <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
            <span>{error}</span>
          </div>
        )}

        <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 gap-4">
          {/* Method */}
          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1">
              Objective Function
            </label>
            <select
              value={method}
              onChange={(e) => setMethod(e.target.value)}
              className="w-full bg-slate-900 text-xs text-slate-200 px-3 py-2 rounded-lg border border-border focus:outline-none focus:ring-1 focus:ring-primary"
            >
              <option value="max_sharpe">Maximum Sharpe (Tangency)</option>
              <option value="min_variance">Global Minimum Variance</option>
              <option value="target_return">Mean-Variance (Target Return)</option>
              <option value="risk_parity">Risk Parity (Equal Risk Contrib)</option>
            </select>
          </div>

          {/* Min & Max Allocation Weights */}
          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1">
              Max Asset Weight (%)
            </label>
            <input
              type="number"
              min="5"
              max="100"
              value={maxWeight}
              onChange={(e) => setMaxWeight(e.target.value)}
              className="w-full bg-slate-900 text-xs text-slate-200 px-3 py-2 rounded-lg border border-border focus:outline-none focus:ring-1 focus:ring-primary font-mono"
            />
          </div>

          {/* Lookback Window */}
          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1">
              Historical Lookback
            </label>
            <select
              value={lookbackDays}
              onChange={(e) => setLookbackDays(e.target.value)}
              className="w-full bg-slate-900 text-xs text-slate-200 px-3 py-2 rounded-lg border border-border focus:outline-none focus:ring-1 focus:ring-primary"
            >
              <option value="90">90 Days</option>
              <option value="180">180 Days</option>
              <option value="252">252 Days (1 Year)</option>
              <option value="504">504 Days (2 Years)</option>
            </select>
          </div>

          {/* Action Button */}
          <div className="flex items-end">
            <button
              onClick={handleRunOptimization}
              disabled={loading || !portfolioId}
              className="w-full py-2 px-4 rounded-lg bg-primary text-white font-semibold text-xs hover:bg-primary/90 transition shadow-sm disabled:opacity-50 flex items-center justify-center gap-2 h-[34px]"
            >
              {loading ? (
                <>
                  <RefreshCw className="w-3.5 h-3.5 animate-spin" />
                  <span>Solving CVXPY...</span>
                </>
              ) : (
                <>
                  <Play className="w-3.5 h-3.5" />
                  <span>Solve Optimal Weights</span>
                </>
              )}
            </button>
          </div>
        </div>
      </div>

      {/* Results Section */}
      {result && (
        <div className="space-y-6 animate-in fade-in duration-200">
          {/* Optimal Portfolio Summary Metrics */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className="bg-card border border-border rounded-xl p-4 shadow-sm">
              <div className="text-slate-400 text-xs font-medium mb-1">Expected Annual Return</div>
              <div className="text-xl font-bold text-emerald-400 font-mono">
                +{result.expected_annual_return.toFixed(2)}%
              </div>
              <div className="text-[11px] text-slate-500 mt-1">Markowitz expected return</div>
            </div>

            <div className="bg-card border border-border rounded-xl p-4 shadow-sm">
              <div className="text-slate-400 text-xs font-medium mb-1">Expected Volatility</div>
              <div className="text-xl font-bold text-slate-200 font-mono">
                {result.expected_annual_volatility.toFixed(2)}%
              </div>
              <div className="text-[11px] text-slate-500 mt-1">Annualized risk standard deviation</div>
            </div>

            <div className="bg-card border border-border rounded-xl p-4 shadow-sm">
              <div className="text-slate-400 text-xs font-medium mb-1">Optimal Sharpe Ratio</div>
              <div className="text-xl font-bold text-primary font-mono">
                {result.sharpe_ratio.toFixed(2)}
              </div>
              <div className="text-[11px] text-slate-500 mt-1">Excess return over risk-free rate</div>
            </div>
          </div>

          {/* Efficient Frontier Chart */}
          <div className="bg-card border border-border rounded-xl p-5 shadow-sm space-y-3">
            <div>
              <h2 className="text-base font-bold text-slate-100">Markowitz Efficient Frontier Curve</h2>
              <p className="text-xs text-slate-400">
                Locus of Pareto-optimal portfolios maximizing return for each discrete risk tier
              </p>
            </div>
            <EfficientFrontierChart frontierPoints={result.efficient_frontier} />
          </div>

          {/* Rebalancing Recommendations Table */}
          <div className="bg-card border border-border rounded-xl overflow-hidden shadow-sm">
            <div className="p-4 border-b border-border bg-slate-900/60">
              <h2 className="text-base font-bold text-slate-100">Suggested Rebalancing Trades</h2>
              <p className="text-xs text-slate-400">
                Actionable rebalancing deltas to align current portfolio with optimal mathematical weights
              </p>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-left border-collapse text-xs">
                <thead>
                  <tr className="border-b border-border bg-slate-900/40 text-slate-400 uppercase font-semibold text-[10px]">
                    <th className="p-3.5">Asset</th>
                    <th className="p-3.5 text-right">Current Weight</th>
                    <th className="p-3.5 text-right">Target Weight</th>
                    <th className="p-3.5 text-right">Difference</th>
                    <th className="p-3.5 text-center">Suggested Action</th>
                    <th className="p-3.5 text-right">Amount ($)</th>
                    <th className="p-3.5 text-right">Est. Shares</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border/40">
                  {result.rebalancing_suggestions.map((trade) => {
                    const isBuy = trade.action === "BUY";
                    const isSell = trade.action === "SELL";
                    return (
                      <tr key={trade.symbol} className="hover:bg-slate-800/30 transition">
                        <td className="p-3.5 font-bold text-slate-100">{trade.symbol}</td>
                        <td className="p-3.5 text-right font-mono text-slate-300">
                          {trade.current_weight.toFixed(1)}%
                        </td>
                        <td className="p-3.5 text-right font-mono text-slate-100 font-semibold">
                          {trade.target_weight.toFixed(1)}%
                        </td>
                        <td className="p-3.5 text-right font-mono">
                          <span
                            className={
                              trade.weight_difference > 0 ? "text-emerald-400" : "text-rose-400"
                            }
                          >
                            {trade.weight_difference > 0 ? "+" : ""}
                            {trade.weight_difference.toFixed(1)}%
                          </span>
                        </td>
                        <td className="p-3.5 text-center">
                          <span
                            className={`px-2.5 py-0.5 rounded text-[10px] font-bold ${
                              isBuy
                                ? "bg-emerald-500/20 text-emerald-400 border border-emerald-500/30"
                                : isSell
                                ? "bg-rose-500/20 text-rose-400 border border-rose-500/30"
                                : "bg-slate-800 text-slate-400"
                            }`}
                          >
                            {trade.action}
                          </span>
                        </td>
                        <td className="p-3.5 text-right font-mono text-slate-200">
                          {trade.suggested_amount > 0 ? formatCurrency(trade.suggested_amount) : "—"}
                        </td>
                        <td className="p-3.5 text-right font-mono text-slate-300">
                          {trade.estimated_shares > 0 ? trade.estimated_shares.toFixed(2) : "—"}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>

            <div className="p-3 bg-slate-900/40 border-t border-border text-[10px] text-slate-500 italic text-center">
              Rebalancing recommendations are informational analytics. No trades are executed automatically.
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
