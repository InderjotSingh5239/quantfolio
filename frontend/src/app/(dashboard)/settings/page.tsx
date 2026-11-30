"use client";

import React, { useState } from "react";
import { Settings, Sparkles, RefreshCw, CheckCircle2, ShieldCheck, Database } from "lucide-react";
import { portfolioService } from "@/services/portfolio";

export default function SettingsPage() {
  const [seeding, setSeeding] = useState(false);
  const [message, setMessage] = useState<string | null>(null);

  const handleReseed = async () => {
    setSeeding(true);
    setMessage(null);
    try {
      await portfolioService.seedDemo();
      setMessage("Demo portfolio successfully reseeded with calibrated assets (AAPL, MSFT, NVDA, SPY, BTC, ETH)!");
    } catch (e: any) {
      setMessage("Failed to seed demo portfolio: " + e.message);
    } finally {
      setSeeding(false);
    }
  };

  return (
    <div className="space-y-6 max-w-4xl">
      <div>
        <h1 className="text-2xl font-bold text-white tracking-tight">Platform Settings</h1>
        <p className="text-xs text-slate-400 mt-0.5">
          System operational status, external data adapters, authentication parameters, and demo sandbox tools.
        </p>
      </div>

      {message && (
        <div className="p-3 bg-emerald-500/10 border border-emerald-500/20 rounded-lg text-emerald-400 text-xs flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4 shrink-0" />
          <span>{message}</span>
        </div>
      )}

      {/* Demo Sandbox Control */}
      <div className="bg-card border border-border rounded-xl p-5 shadow-sm space-y-3">
        <div className="flex items-center gap-2 text-sm font-bold text-slate-100">
          <Sparkles className="w-4 h-4 text-amber-400" />
          <span>Interactive Demo Sandbox</span>
        </div>
        <p className="text-xs text-slate-400 leading-relaxed">
          Instantly reseed your workspace with a balanced multi-asset barbell portfolio featuring historical transactions, real-time quotes, and calculated risk metrics.
        </p>
        <button
          onClick={handleReseed}
          disabled={seeding}
          className="flex items-center gap-2 px-4 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs font-semibold border border-border transition"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${seeding ? "animate-spin" : ""}`} />
          <span>{seeding ? "Reseeding Portfolio..." : "Reseed Demo Portfolio"}</span>
        </button>
      </div>

      {/* Connectivity & Adapters Status */}
      <div className="bg-card border border-border rounded-xl p-5 shadow-sm space-y-4">
        <div className="flex items-center gap-2 text-sm font-bold text-slate-100">
          <Database className="w-4 h-4 text-primary" />
          <span>Market Data & Compute Adapters</span>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs">
          <div className="p-3 bg-slate-900 rounded-lg border border-border space-y-1">
            <div className="font-semibold text-slate-200">Alpaca Market Data</div>
            <div className="text-[11px] text-emerald-400 flex items-center gap-1">
              <span className="w-1.5 h-1.5 rounded-full bg-emerald-400" />
              <span>Active / Sandbox Mode</span>
            </div>
          </div>

          <div className="p-3 bg-slate-900 rounded-lg border border-border space-y-1">
            <div className="font-semibold text-slate-200">Binance 24/7 Crypto</div>
            <div className="text-[11px] text-emerald-400 flex items-center gap-1">
              <span className="w-1.5 h-1.5 rounded-full bg-emerald-400" />
              <span>Public REST Feed Active</span>
            </div>
          </div>

          <div className="p-3 bg-slate-900 rounded-lg border border-border space-y-1">
            <div className="font-semibold text-slate-200">CVXPY Convex Solver</div>
            <div className="text-[11px] text-emerald-400 flex items-center gap-1">
              <span className="w-1.5 h-1.5 rounded-full bg-emerald-400" />
              <span>CLARABEL Engine Ready</span>
            </div>
          </div>
        </div>
      </div>

      {/* Security & Authentication Notice */}
      <div className="bg-card border border-border rounded-xl p-5 shadow-sm space-y-2 text-xs">
        <div className="flex items-center gap-2 font-bold text-slate-100">
          <ShieldCheck className="w-4 h-4 text-emerald-400" />
          <span>Security & User Authorization</span>
        </div>
        <p className="text-slate-400 leading-relaxed">
          Quantfolio enforces strict user-level tenancy (`user_id == current_user.id`) across all SQL queries, preventing cross-user portfolio enumeration. Authentication tokens are verified via Clerk RS256 JWKS validation.
        </p>
      </div>
    </div>
  );
}
