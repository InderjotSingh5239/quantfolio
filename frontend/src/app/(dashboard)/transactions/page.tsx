"use client";

import React, { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { ReceiptText, PlusCircle, ArrowUpRight, ArrowDownLeft } from "lucide-react";
import { portfolioService } from "@/services/portfolio";
import { formatCurrency } from "@/lib/utils";
import { TransactionModal } from "@/components/portfolio/TransactionModal";
import { usePortfolio } from "@/context/PortfolioContext";

export default function TransactionsPage() {
  const { selectedPortfolioId: portfolioId } = usePortfolio();
  const [isTradeModalOpen, setIsTradeModalOpen] = useState(false);

  const { data: transactions = [], refetch } = useQuery({
    queryKey: ["transactions", portfolioId],
    queryFn: () => (portfolioId ? portfolioService.listTransactions(portfolioId, 100) : []),
    enabled: !!portfolioId,
  });

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white tracking-tight">Transaction Ledger</h1>
          <p className="text-xs text-slate-400 mt-0.5">
            Audit-grade double-entry transaction records, trade executions, cash deposits and withdrawals.
          </p>
        </div>
        <button
          onClick={() => setIsTradeModalOpen(true)}
          className="flex items-center gap-2 px-4 py-2 rounded-lg bg-primary text-white text-xs font-semibold hover:bg-primary/90 transition shadow-sm self-start sm:self-auto"
        >
          <PlusCircle className="w-4 h-4" />
          <span>New Transaction</span>
        </button>
      </div>

      {/* Transactions Table */}
      <div className="bg-card border border-border rounded-xl overflow-hidden shadow-sm">
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse text-xs">
            <thead>
              <tr className="border-b border-border bg-slate-900/60 text-slate-400 uppercase font-semibold text-[10px]">
                <th className="p-3.5">Timestamp</th>
                <th className="p-3.5">Type</th>
                <th className="p-3.5">Asset</th>
                <th className="p-3.5 text-right">Quantity</th>
                <th className="p-3.5 text-right">Unit Price</th>
                <th className="p-3.5 text-right">Fees</th>
                <th className="p-3.5 text-right">Net Value</th>
                <th className="p-3.5">Notes</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border/40">
              {transactions.length === 0 ? (
                <tr>
                  <td colSpan={8} className="p-8 text-center text-slate-500">
                    No transactions recorded for this portfolio yet.
                  </td>
                </tr>
              ) : (
                transactions.map((tx) => {
                  const isCredit = tx.type === "DEPOSIT" || tx.type === "SELL" || tx.type === "DIVIDEND";
                  const netVal = tx.quantity * tx.price + (tx.fees || 0);

                  return (
                    <tr key={tx.id} className="hover:bg-slate-800/30 transition">
                      <td className="p-3.5 text-slate-400 font-mono text-[11px]">
                        {new Date(tx.timestamp).toLocaleString()}
                      </td>
                      <td className="p-3.5">
                        <span
                          className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                            tx.type === "BUY"
                              ? "bg-sky-500/20 text-sky-400 border border-sky-500/30"
                              : tx.type === "SELL"
                              ? "bg-amber-500/20 text-amber-400 border border-amber-500/30"
                              : tx.type === "DEPOSIT"
                              ? "bg-emerald-500/20 text-emerald-400 border border-emerald-500/30"
                              : "bg-rose-500/20 text-rose-400 border border-rose-500/30"
                          }`}
                        >
                          {tx.type}
                        </span>
                      </td>
                      <td className="p-3.5 font-bold text-slate-200">
                        {tx.symbol || "USD Cash"}
                      </td>
                      <td className="p-3.5 text-right font-mono text-slate-300">
                        {tx.quantity > 0 ? (tx.quantity >= 1 ? tx.quantity.toFixed(2) : tx.quantity.toFixed(4)) : "—"}
                      </td>
                      <td className="p-3.5 text-right font-mono text-slate-300">
                        {tx.price > 0 ? formatCurrency(tx.price) : "—"}
                      </td>
                      <td className="p-3.5 text-right font-mono text-slate-400">
                        {tx.fees > 0 ? formatCurrency(tx.fees) : "—"}
                      </td>
                      <td className={`p-3.5 text-right font-mono font-bold ${
                        isCredit ? "text-emerald-400" : "text-slate-200"
                      }`}>
                        {formatCurrency(netVal)}
                      </td>
                      <td className="p-3.5 text-slate-400 text-[11px] max-w-xs truncate">
                        {tx.notes || "—"}
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      </div>

      {portfolioId && (
        <TransactionModal
          isOpen={isTradeModalOpen}
          onClose={() => setIsTradeModalOpen(false)}
          portfolioId={portfolioId}
          onSuccess={() => refetch()}
        />
      )}
    </div>
  );
}
