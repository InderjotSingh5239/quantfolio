"use client";

import React from "react";

interface CorrelationHeatmapProps {
  symbols: string[];
  matrix: number[][];
}

export function CorrelationHeatmap({ symbols, matrix }: CorrelationHeatmapProps) {
  if (!symbols || symbols.length === 0 || !matrix || matrix.length === 0) {
    return (
      <div className="h-64 flex items-center justify-center text-slate-500 text-sm">
        Insufficient asset history to compute correlation matrix.
      </div>
    );
  }

  const getColor = (val: number) => {
    // -1: Deep Blue / Purple, 0: Dark Slate, +1: Bright Emerald / Cyan
    if (val > 0.7) return "bg-emerald-500/80 text-emerald-950 font-bold";
    if (val > 0.3) return "bg-emerald-500/40 text-emerald-200 font-semibold";
    if (val > -0.3) return "bg-slate-800 text-slate-300 font-medium";
    if (val > -0.7) return "bg-sky-900/60 text-sky-200 font-semibold";
    return "bg-indigo-900/80 text-indigo-100 font-bold";
  };

  return (
    <div className="overflow-x-auto">
      <div className="inline-block min-w-full align-middle">
        <table className="border-collapse text-xs">
          <thead>
            <tr>
              <th className="p-2 text-left text-slate-400 font-medium"></th>
              {symbols.map((s) => (
                <th key={s} className="p-2 text-center text-slate-300 font-bold w-16">
                  {s}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {symbols.map((rowSym, rIdx) => (
              <tr key={rowSym}>
                <td className="p-2 font-bold text-slate-300 pr-3 text-right">{rowSym}</td>
                {symbols.map((_, cIdx) => {
                  const val = matrix[rIdx]?.[cIdx] ?? (rIdx === cIdx ? 1.0 : 0.0);
                  return (
                    <td key={cIdx} className="p-1 text-center">
                      <div
                        className={`w-14 h-8 flex items-center justify-center rounded transition-all cursor-default text-[11px] ${getColor(
                          val
                        )}`}
                        title={`${rowSym} vs ${symbols[cIdx]}: ${val.toFixed(2)}`}
                      >
                        {val.toFixed(2)}
                      </div>
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
