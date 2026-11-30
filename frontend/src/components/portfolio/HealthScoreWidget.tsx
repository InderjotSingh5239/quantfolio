"use client";

import React from "react";
import { ShieldCheck, Activity, AlertTriangle, CheckCircle2 } from "lucide-react";
import { HealthScore } from "@/types";

interface HealthScoreWidgetProps {
  scoreData?: HealthScore | null;
}

export function HealthScoreWidget({ scoreData }: HealthScoreWidgetProps) {
  if (!scoreData) {
    return (
      <div className="bg-card border border-border rounded-xl p-5 animate-pulse">
        <div className="h-6 w-36 bg-slate-800 rounded mb-4" />
        <div className="h-16 w-24 bg-slate-800 rounded mb-4" />
        <div className="space-y-2">
          <div className="h-4 bg-slate-800 rounded" />
          <div className="h-4 bg-slate-800 rounded" />
        </div>
      </div>
    );
  }

  const { overall_score, rating, components } = scoreData;

  const getRatingColor = (score: number) => {
    if (score >= 80) return "text-emerald-400 border-emerald-500/30 bg-emerald-500/10";
    if (score >= 65) return "text-cyan-400 border-cyan-500/30 bg-cyan-500/10";
    if (score >= 50) return "text-amber-400 border-amber-500/30 bg-amber-500/10";
    return "text-rose-400 border-rose-500/30 bg-rose-500/10";
  };

  return (
    <div className="bg-card border border-border rounded-xl p-5 flex flex-col justify-between relative overflow-hidden shadow-sm">
      {/* Background glow accent */}
      <div className="absolute -right-8 -top-8 w-28 h-28 bg-primary/10 rounded-full blur-2xl pointer-events-none" />

      <div>
        <div className="flex items-center justify-between mb-3">
          <div className="flex items-center gap-2">
            <ShieldCheck className="w-4 h-4 text-primary" />
            <h3 className="text-sm font-semibold text-slate-200">Portfolio Health Score</h3>
          </div>
          <span
            className={`text-[11px] font-bold px-2 py-0.5 rounded-full border ${getRatingColor(
              overall_score
            )}`}
          >
            {rating}
          </span>
        </div>

        {/* Large Score Indicator */}
        <div className="flex items-baseline gap-2 mb-4">
          <span className="text-4xl font-extrabold text-white tracking-tight">
            {overall_score.toFixed(0)}
          </span>
          <span className="text-slate-500 text-sm font-semibold">/ 100</span>
        </div>

        {/* Component breakdown bars */}
        <div className="space-y-2.5 text-xs">
          <div>
            <div className="flex justify-between text-slate-300 font-medium mb-1">
              <span>Diversification</span>
              <span className="font-mono">{components.diversification.toFixed(0)}</span>
            </div>
            <div className="h-1.5 w-full bg-slate-800 rounded-full overflow-hidden">
              <div
                className="h-full bg-cyan-400 rounded-full"
                style={{ width: `${components.diversification}%` }}
              />
            </div>
          </div>

          <div>
            <div className="flex justify-between text-slate-300 font-medium mb-1">
              <span>Concentration Risk</span>
              <span className="font-mono">{components.concentration.toFixed(0)}</span>
            </div>
            <div className="h-1.5 w-full bg-slate-800 rounded-full overflow-hidden">
              <div
                className="h-full bg-emerald-400 rounded-full"
                style={{ width: `${components.concentration}%` }}
              />
            </div>
          </div>

          <div>
            <div className="flex justify-between text-slate-300 font-medium mb-1">
              <span>Volatility & Drawdown</span>
              <span className="font-mono">{components.risk.toFixed(0)}</span>
            </div>
            <div className="h-1.5 w-full bg-slate-800 rounded-full overflow-hidden">
              <div
                className="h-full bg-indigo-400 rounded-full"
                style={{ width: `${components.risk}%` }}
              />
            </div>
          </div>

          <div>
            <div className="flex justify-between text-slate-300 font-medium mb-1">
              <span>Risk-Adjusted Return</span>
              <span className="font-mono">{components.performance.toFixed(0)}</span>
            </div>
            <div className="h-1.5 w-full bg-slate-800 rounded-full overflow-hidden">
              <div
                className="h-full bg-amber-400 rounded-full"
                style={{ width: `${components.performance}%` }}
              />
            </div>
          </div>
        </div>
      </div>

      <div className="mt-4 pt-3 border-t border-border/50 text-[10px] text-slate-500 italic">
        Proprietary analytical metric. Not an official financial agency rating.
      </div>
    </div>
  );
}
