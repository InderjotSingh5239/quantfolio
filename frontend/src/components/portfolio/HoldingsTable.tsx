"use client";

import React, { useState } from "react";
import { Holding } from "@/types";
import { formatCurrency, formatPercent } from "@/lib/utils";
import { ArrowUpDown, Search, TrendingUp, TrendingDown } from "lucide-react";

interface HoldingsTableProps {
  holdings: Holding[];
  onTrade?: (symbol: string, type: string) => void;
}

export function HoldingsTable({ holdings, onTrade }: HoldingsTableProps) {
  const [filterType, setFilterType] = useState<string>("ALL");
  const [searchTerm, setSearchTerm] = useState("");
  const [sortBy, setSortBy] = useState<keyof Holding>("current_value");
  const [sortOrder, setSortOrder] = useState<"asc" | "desc">("desc");

  const filtered = holdings
    .filter((h) => {
      const matchesType = filterType === "ALL" || h.asset_type === filterType;
      const matchesSearch =
        h.symbol.toLowerCase().includes(searchTerm.toLowerCase()) ||
        h.name.toLowerCase().includes(searchTerm.toLowerCase());
      return matchesType && matchesSearch;
    })
    .sort((a, b) => {
      const aVal = a[sortBy];
      const bVal = b[sortBy];
      if (typeof aVal === "number" && typeof bVal === "number") {
        return sortOrder === "asc" ? aVal - bVal : bVal - aVal;
      }
      return 0;
    });

  const handleSort = (field: keyof Holding) => {
    if (sortBy === field) {
      setSortOrder(sortOrder === "asc" ? "desc" : "asc");
    } else {
      setSortBy(field);
      setSortOrder("desc");
    }
  };

  return (
    <div className="bg-card border border-border rounded-xl overflow-hidden shadow-sm">
      {/* Table Toolbar */}
      <div className="p-4 border-b border-border flex flex-col sm:flex-row items-center justify-between gap-3 bg-slate-900/40">
        {/* Filters */}
        <div className="flex items-center gap-1.5 w-full sm:w-auto overflow-x-auto">
          {["ALL", "STOCK", "ETF", "CRYPTO"].map((t) => (
            <button
              key={t}
              onClick={() => setFilterType(t)}
              className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition ${
                filterType === t
                  ? "bg-primary text-white"
                  : "bg-slate-800/80 text-slate-400 hover:text-slate-200"
              }`}
            >
              {t}
            </button>
          ))}
        </div>

        {/* Search */}
        <div className="relative w-full sm:w-64">
          <Search className="w-3.5 h-3.5 text-slate-400 absolute left-3 top-2.5 pointer-events-none" />
          <input
            type="text"
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            placeholder="Filter holdings..."
            className="w-full bg-slate-950 text-xs text-slate-200 pl-8 pr-3 py-1.5 rounded-lg border border-border focus:outline-none focus:ring-1 focus:ring-primary"
          />
        </div>
      </div>

      {/* Table Content */}
      <div className="overflow-x-auto">
        <table className="w-full text-left border-collapse text-xs">
          <thead>
            <tr className="border-b border-border bg-slate-900/60 text-slate-400 uppercase font-semibold text-[10px] tracking-wider">
              <th className="p-3.5 cursor-pointer" onClick={() => handleSort("symbol")}>
                <div className="flex items-center gap-1">
                  Asset <ArrowUpDown className="w-3 h-3" />
                </div>
              </th>
              <th className="p-3.5 text-right cursor-pointer" onClick={() => handleSort("quantity")}>
                Quantity
              </th>
              <th className="p-3.5 text-right cursor-pointer" onClick={() => handleSort("average_cost")}>
                Avg Cost
              </th>
              <th className="p-3.5 text-right cursor-pointer" onClick={() => handleSort("current_price")}>
                Price
              </th>
              <th className="p-3.5 text-right cursor-pointer" onClick={() => handleSort("current_value")}>
                Market Value
              </th>
              <th className="p-3.5 text-right cursor-pointer" onClick={() => handleSort("unrealized_pnl")}>
                Unrealized P&L
              </th>
              <th className="p-3.5 text-right cursor-pointer" onClick={() => handleSort("weight")}>
                Weight
              </th>
              {onTrade && <th className="p-3.5 text-center">Action</th>}
            </tr>
          </thead>
          <tbody className="divide-y divide-border/40">
            {filtered.length === 0 ? (
              <tr>
                <td colSpan={8} className="p-8 text-center text-slate-500">
                  No matching holdings found in this portfolio.
                </td>
              </tr>
            ) : (
              filtered.map((h) => {
                const isProfitable = h.unrealized_pnl >= 0;
                return (
                  <tr key={h.id} className="hover:bg-slate-800/40 transition">
                    <td className="p-3.5">
                      <div className="flex items-center gap-2">
                        <span className="font-bold text-slate-100">{h.symbol}</span>
                        <span className="text-[9px] font-semibold px-1.5 py-0.5 rounded bg-slate-800 text-slate-400">
                          {h.asset_type}
                        </span>
                      </div>
                      <div className="text-[11px] text-slate-400 truncate max-w-[140px]">{h.name}</div>
                    </td>
                    <td className="p-3.5 text-right font-mono text-slate-200">
                      {h.quantity >= 1 ? h.quantity.toFixed(2) : h.quantity.toFixed(4)}
                    </td>
                    <td className="p-3.5 text-right font-mono text-slate-300">
                      {formatCurrency(h.average_cost)}
                    </td>
                    <td className="p-3.5 text-right font-mono text-slate-100 font-semibold">
                      {formatCurrency(h.current_price)}
                    </td>
                    <td className="p-3.5 text-right font-mono font-bold text-slate-100">
                      {formatCurrency(h.current_value)}
                    </td>
                    <td className="p-3.5 text-right font-mono">
                      <div className={`font-semibold flex items-center justify-end gap-1 ${
                        isProfitable ? "text-emerald-400" : "text-rose-400"
                      }`}>
                        {isProfitable ? (
                          <TrendingUp className="w-3 h-3" />
                        ) : (
                          <TrendingDown className="w-3 h-3" />
                        )}
                        <span>{formatCurrency(h.unrealized_pnl)}</span>
                      </div>
                      <div className={`text-[10px] font-medium ${
                        isProfitable ? "text-emerald-500" : "text-rose-500"
                      }`}>
                        {formatPercent(h.unrealized_pnl_percent)}
                      </div>
                    </td>
                    <td className="p-3.5 text-right font-semibold text-slate-200">
                      {(h.weight * 100).toFixed(1)}%
                    </td>
                    {onTrade && (
                      <td className="p-3.5 text-center">
                        <button
                          onClick={() => onTrade(h.symbol, h.asset_type)}
                          className="px-2.5 py-1 rounded bg-slate-800 hover:bg-primary hover:text-white text-slate-300 text-[11px] font-semibold transition"
                        >
                          Trade
                        </button>
                      </td>
                    )}
                  </tr>
                );
              })
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
