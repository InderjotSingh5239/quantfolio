"use client";

import React, { useState } from "react";
import { TrendingUp, Play, RefreshCw, AlertTriangle, ShieldAlert, DollarSign } from "lucide-react";
import { simulationService } from "@/services/simulation";
import { formatCurrency, formatPercent } from "@/lib/utils";
import { MonteCarloFanChart } from "@/components/charts/MonteCarloFanChart";
import { MonteCarloResult } from "@/types";
import { usePortfolio } from "@/context/PortfolioContext";

export default function SimulatorPage() {
  const { selectedPortfolioId: portfolioId } = usePortfolio();
  const [horizonDays, setHorizonDays] = useState("90");
  const [numSims, setNumSims] = useState("5000");
  const [targetValue, setTargetValue] = useState("");

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<MonteCarloResult | null>(null);

  const handleRunSimulation = async () => {
    if (!portfolioId) return;
    setError(null);
    setLoading(true);

    try {
      const res = await simulationService.runSimulation({
        portfolio_id: portfolioId,
        horizon_days: parseInt(horizonDays),
        num_simulations: parseInt(numSims),
        target_value: targetValue ? parseFloat(targetValue) : undefined,
      });
      setResult(res);
    } catch (err: any) {
      setError(err.message || "Failed to execute simulation.");
    } finally {
      setLoading(false);
    }
  };

  const simSummary = result?.simulation.summary;

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-white tracking-tight">Monte Carlo & Stress Testing</h1>
        <p className="text-xs text-slate-400 mt-0.5">
          Stochastic geometric Brownian motion projections across 5,000+ paths and macroeconomic stress shock matrices.
        </p>
      </div>

      {/* Simulator Controls Card */}
      <div className="bg-card border border-border rounded-xl p-5 shadow-sm space-y-4">
        <div className="flex items-center gap-2 text-sm font-bold text-slate-200 border-b border-border/60 pb-3">
          <TrendingUp className="w-4 h-4 text-primary" />
          <span>Simulation Configuration</span>
        </div>

        {error && (
          <div className="p-3 bg-rose-500/10 border border-rose-500/20 rounded-lg text-rose-400 text-xs">
            {error}
          </div>
        )}

        <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 gap-4">
          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1">
              Projection Horizon
            </label>
            <select
              value={horizonDays}
              onChange={(e) => setHorizonDays(e.target.value)}
              className="w-full bg-slate-900 text-xs text-slate-200 px-3 py-2 rounded-lg border border-border focus:outline-none focus:ring-1 focus:ring-primary"
            >
              <option value="30">30 Days (1 Month)</option>
              <option value="90">90 Days (Quarterly)</option>
              <option value="180">180 Days (Half Year)</option>
              <option value="365">365 Days (1 Year)</option>
            </select>
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1">
              Simulation Paths
            </label>
            <select
              value={numSims}
              onChange={(e) => setNumSims(e.target.value)}
              className="w-full bg-slate-900 text-xs text-slate-200 px-3 py-2 rounded-lg border border-border focus:outline-none focus:ring-1 focus:ring-primary"
            >
              <option value="1000">1,000 Paths (Fast)</option>
              <option value="5000">5,000 Paths (Standard)</option>
              <option value="10000">10,000 Paths (High-Precision)</option>
            </select>
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1">
              Target Portfolio Value ($)
            </label>
            <input
              type="number"
              value={targetValue}
              onChange={(e) => setTargetValue(e.target.value)}
              placeholder="e.g. 150000"
              className="w-full bg-slate-900 text-xs text-slate-200 px-3 py-2 rounded-lg border border-border focus:outline-none focus:ring-1 focus:ring-primary font-mono"
            />
          </div>

          <div className="flex items-end">
            <button
              onClick={handleRunSimulation}
              disabled={loading || !portfolioId}
              className="w-full py-2 px-4 rounded-lg bg-primary text-white font-semibold text-xs hover:bg-primary/90 transition shadow-sm disabled:opacity-50 flex items-center justify-center gap-2 h-[34px]"
            >
              {loading ? (
                <>
                  <RefreshCw className="w-3.5 h-3.5 animate-spin" />
                  <span>Simulating Paths...</span>
                </>
              ) : (
                <>
                  <Play className="w-3.5 h-3.5" />
                  <span>Run Simulation</span>
                </>
              )}
            </button>
          </div>
        </div>
      </div>

      {/* Results Section */}
      {result && (
        <div className="space-y-6 animate-in fade-in duration-200">
          {/* Summary Metric Cards */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <div className="bg-card border border-border rounded-xl p-4 shadow-sm">
              <div className="text-slate-400 text-xs font-medium mb-1">Median Terminal Value</div>
              <div className="text-xl font-bold text-white font-mono">
                {formatCurrency(simSummary?.median_terminal_value || 0)}
              </div>
              <div className="text-[11px] text-slate-500 mt-1">50th percentile outcome</div>
            </div>

            <div className="bg-card border border-border rounded-xl p-4 shadow-sm">
              <div className="text-slate-400 text-xs font-medium mb-1">Worst 5% Outcome</div>
              <div className="text-xl font-bold text-rose-400 font-mono">
                {formatCurrency(simSummary?.worst_5th_percentile || 0)}
              </div>
              <div className="text-[11px] text-slate-500 mt-1">95% statistical floor</div>
            </div>

            <div className="bg-card border border-border rounded-xl p-4 shadow-sm">
              <div className="text-slate-400 text-xs font-medium mb-1">Probability of Loss</div>
              <div className="text-xl font-bold text-amber-400 font-mono">
                {simSummary?.probability_of_loss.toFixed(1)}%
              </div>
              <div className="text-[11px] text-slate-500 mt-1">Paths terminating below start</div>
            </div>

            <div className="bg-card border border-border rounded-xl p-4 shadow-sm">
              <div className="text-slate-400 text-xs font-medium mb-1">Probability of Target</div>
              <div className="text-xl font-bold text-emerald-400 font-mono">
                {simSummary?.probability_of_target ? `${simSummary.probability_of_target.toFixed(1)}%` : "—"}
              </div>
              <div className="text-[11px] text-slate-500 mt-1">Exceeding specified goal</div>
            </div>
          </div>

          {/* Fan Chart */}
          <div className="bg-card border border-border rounded-xl p-5 shadow-sm space-y-3">
            <div>
              <h2 className="text-base font-bold text-slate-100">Percentile Projection Fan Chart</h2>
              <p className="text-xs text-slate-400">
                5th to 95th percentile trajectory cone across the {horizonDays}-day horizon
              </p>
            </div>
            <MonteCarloFanChart fanChart={result.simulation.fan_chart} />
          </div>

          {/* Scenario Stress Testing Matrix */}
          <div className="bg-card border border-border rounded-xl overflow-hidden shadow-sm">
            <div className="p-4 border-b border-border bg-slate-900/60">
              <h2 className="text-base font-bold text-slate-100">Macroeconomic Stress Test Matrix</h2>
              <p className="text-xs text-slate-400">
                Simulated portfolio drawdown impacts under acute market shocks
              </p>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-left border-collapse text-xs">
                <thead>
                  <tr className="border-b border-border bg-slate-900/40 text-slate-400 uppercase font-semibold text-[10px]">
                    <th className="p-3.5">Scenario</th>
                    <th className="p-3.5">Description</th>
                    <th className="p-3.5 text-right">Current Value</th>
                    <th className="p-3.5 text-right">Stressed Value</th>
                    <th className="p-3.5 text-right">Estimated Loss</th>
                    <th className="p-3.5 text-right">Impact (%)</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border/40">
                  {result.stress_testing.map((sc) => (
                    <tr key={sc.scenario} className="hover:bg-slate-800/30 transition">
                      <td className="p-3.5 font-bold text-slate-100">{sc.scenario}</td>
                      <td className="p-3.5 text-slate-400 text-[11px] max-w-xs">{sc.description}</td>
                      <td className="p-3.5 text-right font-mono text-slate-300">
                        {formatCurrency(sc.current_value)}
                      </td>
                      <td className="p-3.5 text-right font-mono text-slate-200 font-semibold">
                        {formatCurrency(sc.stressed_value)}
                      </td>
                      <td className="p-3.5 text-right font-mono text-rose-400 font-bold">
                        -{formatCurrency(sc.loss_amount)}
                      </td>
                      <td className="p-3.5 text-right font-mono">
                        <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-rose-500/20 text-rose-400 border border-rose-500/30">
                          -{sc.loss_percentage.toFixed(1)}%
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
