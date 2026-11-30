"use client";

import React, { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Search, ChevronDown, Sparkles, RefreshCw, Zap } from "lucide-react";
import { portfolioService } from "@/services/portfolio";
import { assetService } from "@/services/assets";
import { AssetSearchItem } from "@/types";

interface HeaderProps {
  selectedPortfolioId: string;
  onSelectPortfolio: (id: string) => void;
  onOpenTradeModal?: () => void;
}

export function Header({
  selectedPortfolioId,
  onSelectPortfolio,
  onOpenTradeModal,
}: HeaderProps) {
  const [searchQuery, setSearchQuery] = useState("");
  const [searchResults, setSearchResults] = useState<AssetSearchItem[]>([]);
  const [isSearching, setIsSearching] = useState(false);

  // Fetch portfolios
  const { data: portfolios = [], refetch: refetchPortfolios } = useQuery({
    queryKey: ["portfolios"],
    queryFn: portfolioService.listPortfolios,
  });

  const selectedPortfolio = portfolios.find((p) => p.id === selectedPortfolioId) || portfolios[0];

  const handleSearch = async (val: string) => {
    setSearchQuery(val);
    if (val.trim().length >= 1) {
      setIsSearching(true);
      try {
        const results = await assetService.search(val);
        setSearchResults(results);
      } catch {
        setSearchResults([]);
      } finally {
        setIsSearching(false);
      }
    } else {
      setSearchResults([]);
    }
  };

  return (
    <header className="h-16 px-6 bg-[#0c1222]/80 backdrop-blur-md border-b border-border flex items-center justify-between sticky top-0 z-30">
      {/* Portfolio Selector & Freshness */}
      <div className="flex items-center gap-4">
        <div className="relative">
          <select
            value={selectedPortfolio?.id || ""}
            onChange={(e) => onSelectPortfolio(e.target.value)}
            className="appearance-none bg-slate-900 text-slate-200 text-sm font-semibold pl-3.5 pr-9 py-2 rounded-lg border border-border hover:border-slate-600 focus:outline-none focus:ring-1 focus:ring-primary cursor-pointer transition-colors"
          >
            {portfolios.map((p) => (
              <option key={p.id} value={p.id}>
                {p.name} ({p.base_currency})
              </option>
            ))}
          </select>
          <ChevronDown className="w-4 h-4 text-slate-400 absolute right-3 top-3 pointer-events-none" />
        </div>

        {/* Data freshness badge */}
        <div className="hidden sm:flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-emerald-500/10 border border-emerald-500/20 text-emerald-400 text-xs font-medium">
          <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse" />
          <span>Real-time Normalized Feed</span>
        </div>
      </div>

      {/* Global Asset Search */}
      <div className="relative w-72 max-w-sm hidden md:block">
        <div className="relative">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5 pointer-events-none" />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => handleSearch(e.target.value)}
            placeholder="Search stocks, ETFs, crypto..."
            className="w-full bg-slate-900/90 text-sm text-slate-200 pl-9 pr-4 py-1.5 rounded-lg border border-border focus:outline-none focus:ring-1 focus:ring-primary placeholder:text-slate-500"
          />
        </div>

        {/* Search Results Dropdown */}
        {searchResults.length > 0 && (
          <div className="absolute left-0 right-0 top-11 bg-slate-900 border border-border rounded-lg shadow-xl overflow-hidden z-50">
            {searchResults.map((asset) => (
              <div
                key={asset.symbol}
                onClick={() => {
                  setSearchQuery("");
                  setSearchResults([]);
                  if (onOpenTradeModal) onOpenTradeModal();
                }}
                className="px-3.5 py-2 hover:bg-slate-800 cursor-pointer flex items-center justify-between border-b border-border/40 last:border-0"
              >
                <div>
                  <div className="font-semibold text-sm text-slate-100 flex items-center gap-2">
                    {asset.symbol}
                    <span className="text-[10px] uppercase font-bold px-1.5 py-0.5 rounded bg-slate-800 text-slate-400">
                      {asset.asset_type}
                    </span>
                  </div>
                  <div className="text-xs text-slate-400 truncate max-w-[180px]">{asset.name}</div>
                </div>
                <div className="text-xs text-primary font-medium hover:underline">Trade</div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Action Buttons & User Menu */}
      <div className="flex items-center gap-3">
        {onOpenTradeModal && (
          <button
            onClick={onOpenTradeModal}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-primary text-white text-xs font-semibold hover:bg-primary/90 transition shadow-sm"
          >
            <Zap className="w-3.5 h-3.5" />
            <span>New Trade</span>
          </button>
        )}

        {/* Demo Mode Badge */}
        <div className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-slate-800/80 border border-border text-xs text-slate-300 font-medium">
          <Sparkles className="w-3.5 h-3.5 text-amber-400" />
          <span className="hidden sm:inline">Demo Investor</span>
        </div>
      </div>
    </header>
  );
}
