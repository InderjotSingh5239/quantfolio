"use client";

import React, { useState } from "react";
import { Bell, ShieldAlert, Plus, CheckCircle2 } from "lucide-react";
import { formatPercent } from "@/lib/utils";
import { usePortfolio } from "@/context/PortfolioContext";

export default function AlertsPage() {
  const { selectedPortfolioId: portfolioId } = usePortfolio();
  const [alerts, setAlerts] = useState([
    {
      id: "1",
      type: "MAX_DRAWDOWN",
      threshold: 12.0,
      enabled: true,
      lastTriggered: "Never",
      description: "Trigger alert if portfolio drawdown declines beyond 12%",
    },
    {
      id: "2",
      type: "VOLATILITY_SPIKE",
      threshold: 25.0,
      enabled: true,
      lastTriggered: "Never",
      description: "Trigger alert if annualized rolling volatility spikes above 25%",
    },
    {
      id: "3",
      type: "CONCENTRATION_LIMIT",
      threshold: 35.0,
      enabled: false,
      lastTriggered: "Never",
      description: "Trigger alert if any single holding exceeds 35% portfolio weight",
    },
  ]);

  const toggleAlert = (id: string) => {
    setAlerts((prev) =>
      prev.map((a) => (a.id === id ? { ...a, enabled: !a.enabled } : a))
    );
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white tracking-tight">Risk Guardrails & Alerts</h1>
        <p className="text-xs text-slate-400 mt-0.5">
          Autonomous background monitoring for drawdown excursions, volatility spikes, and concentration limits.
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {alerts.map((a) => (
          <div
            key={a.id}
            className="bg-card border border-border rounded-xl p-5 shadow-sm space-y-4 flex flex-col justify-between"
          >
            <div>
              <div className="flex items-center justify-between mb-2">
                <div className="flex items-center gap-2">
                  <ShieldAlert className="w-4 h-4 text-primary" />
                  <h3 className="font-bold text-sm text-slate-100">{a.type}</h3>
                </div>
                <button
                  onClick={() => toggleAlert(a.id)}
                  className={`px-2.5 py-1 rounded-full text-[10px] font-bold transition ${
                    a.enabled
                      ? "bg-emerald-500/20 text-emerald-400 border border-emerald-500/30"
                      : "bg-slate-800 text-slate-500"
                  }`}
                >
                  {a.enabled ? "ACTIVE" : "PAUSED"}
                </button>
              </div>

              <div className="text-2xl font-bold text-white font-mono mb-2">
                {a.threshold.toFixed(1)}%
              </div>

              <p className="text-xs text-slate-400 leading-relaxed">{a.description}</p>
            </div>

            <div className="pt-3 border-t border-border/50 flex items-center justify-between text-[11px] text-slate-500">
              <span>Last triggered:</span>
              <span className="font-mono text-slate-400">{a.lastTriggered}</span>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
