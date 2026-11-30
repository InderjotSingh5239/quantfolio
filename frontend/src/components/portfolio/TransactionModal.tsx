"use client";

import React, { useState, useEffect } from "react";
import { X, ArrowRightLeft, DollarSign, AlertCircle } from "lucide-react";
import { portfolioService } from "@/services/portfolio";
import { assetService } from "@/services/assets";
import { formatCurrency } from "@/lib/utils";

interface TransactionModalProps {
  isOpen: boolean;
  onClose: () => void;
  portfolioId: string;
  initialSymbol?: string;
  initialType?: string;
  onSuccess?: () => void;
}

export function TransactionModal({
  isOpen,
  onClose,
  portfolioId,
  initialSymbol = "AAPL",
  initialType = "stock",
  onSuccess,
}: TransactionModalProps) {
  const [txType, setTxType] = useState<"BUY" | "SELL" | "DEPOSIT" | "WITHDRAWAL">("BUY");
  const [symbol, setSymbol] = useState(initialSymbol);
  const [assetType, setAssetType] = useState(initialType);
  const [quantity, setQuantity] = useState("10");
  const [price, setPrice] = useState("0");
  const [fees, setFees] = useState("0");
  const [notes, setNotes] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Auto-fetch current price when symbol changes
  useEffect(() => {
    if (txType === "BUY" || txType === "SELL") {
      let isMounted = true;
      assetService
        .getQuote(symbol, assetType)
        .then((q) => {
          if (isMounted && q && q.price > 0) {
            setPrice(q.price.toString());
          }
        })
        .catch(() => {});
      return () => {
        isMounted = false;
      };
    }
  }, [symbol, assetType, txType]);

  if (!isOpen) return null;

  const totalValue =
    (parseFloat(quantity) || 0) * (parseFloat(price) || 0) + (parseFloat(fees) || 0);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);

    try {
      const q = parseFloat(quantity);
      const p = parseFloat(price);
      const f = parseFloat(fees) || 0;

      if (isNaN(q) || q <= 0) {
        throw new Error("Quantity must be greater than zero.");
      }
      if (isNaN(p) || p < 0) {
        throw new Error("Price cannot be negative.");
      }

      await portfolioService.recordTransaction(portfolioId, {
        type: txType,
        quantity: q,
        price: p,
        fees: f,
        symbol: txType === "DEPOSIT" || txType === "WITHDRAWAL" ? undefined : symbol.toUpperCase().trim(),
        asset_type: assetType,
        notes: notes || undefined,
      });

      if (onSuccess) onSuccess();
      onClose();
    } catch (err: any) {
      setError(err.message || "Failed to execute transaction.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 bg-black/70 backdrop-blur-sm flex items-center justify-center p-4">
      <div className="bg-card border border-border rounded-xl w-full max-w-md overflow-hidden shadow-2xl animate-in fade-in zoom-in-95 duration-150">
        {/* Modal Header */}
        <div className="px-5 py-4 border-b border-border flex items-center justify-between bg-slate-900/60">
          <div className="flex items-center gap-2">
            <ArrowRightLeft className="w-4 h-4 text-primary" />
            <h3 className="font-bold text-slate-100 text-sm">Execute Trade / Record Cash</h3>
          </div>
          <button
            onClick={onClose}
            className="text-slate-400 hover:text-slate-200 p-1 rounded-lg hover:bg-slate-800 transition"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Modal Form */}
        <form onSubmit={handleSubmit} className="p-5 space-y-4">
          {error && (
            <div className="p-3 bg-rose-500/10 border border-rose-500/20 rounded-lg text-rose-400 text-xs flex items-start gap-2">
              <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
              <span>{error}</span>
            </div>
          )}

          {/* Transaction Type Tabs */}
          <div className="grid grid-cols-4 gap-1 p-1 bg-slate-900 rounded-lg border border-border">
            {(["BUY", "SELL", "DEPOSIT", "WITHDRAWAL"] as const).map((t) => (
              <button
                key={t}
                type="button"
                onClick={() => setTxType(t)}
                className={`py-1.5 text-xs font-bold rounded-md transition ${
                  txType === t
                    ? t === "BUY" || t === "DEPOSIT"
                      ? "bg-emerald-600 text-white"
                      : "bg-rose-600 text-white"
                    : "text-slate-400 hover:text-slate-200"
                }`}
              >
                {t}
              </button>
            ))}
          </div>

          {/* Symbol & Type (Only for BUY/SELL) */}
          {(txType === "BUY" || txType === "SELL") && (
            <div className="grid grid-cols-3 gap-3">
              <div className="col-span-2">
                <label className="block text-xs font-medium text-slate-300 mb-1">
                  Ticker Symbol
                </label>
                <input
                  type="text"
                  value={symbol}
                  onChange={(e) => setSymbol(e.target.value.toUpperCase())}
                  placeholder="e.g. AAPL, BTC, SPY"
                  className="w-full bg-slate-900 text-sm text-slate-100 px-3 py-2 rounded-lg border border-border focus:outline-none focus:ring-1 focus:ring-primary uppercase font-bold"
                  required
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1">Type</label>
                <select
                  value={assetType}
                  onChange={(e) => setAssetType(e.target.value)}
                  className="w-full bg-slate-900 text-xs text-slate-200 px-2.5 py-2 rounded-lg border border-border focus:outline-none focus:ring-1 focus:ring-primary"
                >
                  <option value="stock">Stock</option>
                  <option value="etf">ETF</option>
                  <option value="crypto">Crypto</option>
                </select>
              </div>
            </div>
          )}

          {/* Quantity & Price */}
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">
                {txType === "DEPOSIT" || txType === "WITHDRAWAL" ? "Units" : "Quantity"}
              </label>
              <input
                type="number"
                step="any"
                value={quantity}
                onChange={(e) => setQuantity(e.target.value)}
                className="w-full bg-slate-900 text-sm text-slate-100 px-3 py-2 rounded-lg border border-border focus:outline-none focus:ring-1 focus:ring-primary font-mono"
                required
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">
                {txType === "DEPOSIT" || txType === "WITHDRAWAL" ? "Amount ($)" : "Unit Price ($)"}
              </label>
              <input
                type="number"
                step="any"
                value={price}
                onChange={(e) => setPrice(e.target.value)}
                className="w-full bg-slate-900 text-sm text-slate-100 px-3 py-2 rounded-lg border border-border focus:outline-none focus:ring-1 focus:ring-primary font-mono"
                required
              />
            </div>
          </div>

          {/* Fees & Total Summary */}
          <div className="p-3 bg-slate-900/60 rounded-lg border border-border/80 flex items-center justify-between text-xs">
            <span className="text-slate-400">Total Transaction Value:</span>
            <span className="font-bold text-sm text-white font-mono">
              {formatCurrency(totalValue)}
            </span>
          </div>

          {/* Submit Action */}
          <button
            type="submit"
            disabled={loading}
            className="w-full py-2.5 px-4 rounded-lg bg-primary text-white font-semibold text-sm hover:bg-primary/90 transition shadow-md disabled:opacity-50 flex items-center justify-center gap-2"
          >
            {loading ? "Processing Accounting..." : `Confirm ${txType}`}
          </button>
        </form>
      </div>
    </div>
  );
}
