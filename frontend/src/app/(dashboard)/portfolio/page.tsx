"use client";

import React, { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { DollarSign, Wallet, TrendingUp, PlusCircle } from "lucide-react";
import { portfolioService } from "@/services/portfolio";
import { formatCurrency, formatPercent } from "@/lib/utils";
import { HoldingsTable } from "@/components/portfolio/HoldingsTable";
import { TransactionModal } from "@/components/portfolio/TransactionModal";
import { usePortfolio } from "@/context/PortfolioContext";

export default function PortfolioPage() {
  const { selectedPortfolioId: portfolioId } = usePortfolio();
  const [isTradeModalOpen, setIsTradeModalOpen] = useState(false);
  const [tradeSymbol, setTradeSymbol] = useState("AAPL");
  const [tradeType, setTradeType] = useState("stock");

  const { data: summary, refetch } = useQuery({
    queryKey: ["portfolio-summary", portfolioId],
    queryFn: () => (portfolioId ? portfolioService.getPortfolio(portfolioId) : null),
    enabled: !!portfolioId,
  });

  const p = summary?.portfolio;
  const holdings = summary?.holdings || [];

  const handleOpenTrade = (symbol: string, type: string) => {
    setTradeSymbol(symbol);
    setTradeType(type.toLowerCase());
    setIsTradeModalOpen(true);
  };

  return (
    <div className="space-y-6">
      {/* Header Banner */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white tracking-tight">
            {p?.name || "Portfolio Positions"}
          </h1>
          <p className="text-xs text-slate-400 mt-0.5">
            Real-time average-cost accounting, position valuations, and cash management.
          </p>
        </div>
        <div className="flex items-center gap-3">
          <button
            onClick={() => setIsTradeModalOpen(true)}
            className="flex items-center gap-2 px-4 py-2 rounded-lg bg-primary text-white text-xs font-semibold hover:bg-primary/90 transition shadow-sm"
          >
            <PlusCircle className="w-4 h-4" />
            <span>Record Transaction</span>
          </button>
        </div>
      </div>

      {/* Accounting Summary Cards */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <div className="bg-card border border-border rounded-xl p-4 shadow-sm">
          <div className="text-slate-400 text-xs font-medium mb-1">Total Valuation</div>
          <div className="text-xl font-bold text-white font-mono">
            {formatCurrency(p?.total_value || 0)}
          </div>
          <div className="text-[11px] text-slate-500 mt-1">Cash + Market Holdings</div>
        </div>

        <div className="bg-card border border-border rounded-xl p-4 shadow-sm">
          <div className="text-slate-400 text-xs font-medium mb-1">Cost Basis</div>
          <div className="text-xl font-bold text-slate-200 font-mono">
            {formatCurrency(p?.total_cost_basis || 0)}
          </div>
          <div className="text-[11px] text-slate-500 mt-1">Cumulative invested capital</div>
        </div>

        <div className="bg-card border border-border rounded-xl p-4 shadow-sm">
          <div className="text-slate-400 text-xs font-medium mb-1">Unrealized P&L</div>
          <div
            className={`text-xl font-bold font-mono ${
              (p?.unrealized_pnl || 0) >= 0 ? "text-emerald-400" : "text-rose-400"
            }`}
          >
            {formatCurrency(p?.unrealized_pnl || 0)}
          </div>
          <div className="text-[11px] font-semibold mt-1">
            {formatPercent(p?.unrealized_pnl_percent || 0)}
          </div>
        </div>

        <div className="bg-card border border-border rounded-xl p-4 shadow-sm">
          <div className="text-slate-400 text-xs font-medium mb-1">Cash Reserve</div>
          <div className="text-xl font-bold text-slate-200 font-mono">
            {formatCurrency(p?.cash || 0)}
          </div>
          <div className="text-[11px] text-slate-500 mt-1">
            {p && p.total_value > 0 ? `${((p.cash / p.total_value) * 100).toFixed(1)}% portfolio weight` : "0%"}
          </div>
        </div>
      </div>

      {/* Holdings Table Section */}
      <div className="space-y-3">
        <h2 className="text-base font-bold text-slate-100">Holdings Ledger ({holdings.length})</h2>
        <HoldingsTable holdings={holdings} onTrade={handleOpenTrade} />
      </div>

      {/* Trade Modal */}
      {portfolioId && (
        <TransactionModal
          isOpen={isTradeModalOpen}
          onClose={() => setIsTradeModalOpen(false)}
          portfolioId={portfolioId}
          initialSymbol={tradeSymbol}
          initialType={tradeType}
          onSuccess={() => refetch()}
        />
      )}
    </div>
  );
}
