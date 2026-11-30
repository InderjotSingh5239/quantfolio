"use client";

import React from "react";
import {
  ResponsiveContainer,
  ScatterChart,
  Scatter,
  XAxis,
  YAxis,
  ZAxis,
  Tooltip,
  CartesianGrid,
  Cell,
} from "recharts";
import { formatPercent } from "@/lib/utils";
import { EfficientFrontierPoint } from "@/types";

interface EfficientFrontierChartProps {
  frontierPoints: EfficientFrontierPoint[];
  currentPortfolio?: { return: number; volatility: number };
}

export function EfficientFrontierChart({
  frontierPoints,
  currentPortfolio,
}: EfficientFrontierChartProps) {
  if (!frontierPoints || frontierPoints.length === 0) {
    return (
      <div className="h-72 flex items-center justify-center text-slate-500 text-sm">
        Run portfolio optimization to generate the Markowitz Efficient Frontier curve.
      </div>
    );
  }

  // Find min variance and max Sharpe
  let minVarPt = frontierPoints[0];
  let maxSharpePt = frontierPoints[0];

  for (const pt of frontierPoints) {
    if (pt.expected_volatility < minVarPt.expected_volatility) minVarPt = pt;
    if (pt.sharpe_ratio > maxSharpePt.sharpe_ratio) maxSharpePt = pt;
  }

  const data = frontierPoints.map((pt) => {
    const isMinVar = pt === minVarPt;
    const isMaxSharpe = pt === maxSharpePt;
    let label = "Optimal Portfolio";
    let color = "#38bdf8"; // Sky

    if (isMaxSharpe) {
      label = "Max Sharpe Portfolio";
      color = "#10b981"; // Emerald
    } else if (isMinVar) {
      label = "Min Variance Portfolio";
      color = "#a855f7"; // Purple
    }

    return {
      volatility: pt.expected_volatility * 100,
      return: pt.expected_return * 100,
      sharpe: pt.sharpe_ratio,
      label,
      color,
      isHighlighted: isMinVar || isMaxSharpe,
    };
  });

  return (
    <div className="space-y-3">
      {/* Legend Badges */}
      <div className="flex items-center gap-4 text-xs">
        <div className="flex items-center gap-1.5">
          <span className="w-2.5 h-2.5 rounded-full bg-emerald-500" />
          <span className="text-slate-300 font-medium">Max Sharpe</span>
        </div>
        <div className="flex items-center gap-1.5">
          <span className="w-2.5 h-2.5 rounded-full bg-purple-500" />
          <span className="text-slate-300 font-medium">Min Variance</span>
        </div>
        <div className="flex items-center gap-1.5">
          <span className="w-2.5 h-2.5 rounded-full bg-sky-400" />
          <span className="text-slate-400">Frontier Points</span>
        </div>
      </div>

      <div className="h-72 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <ScatterChart margin={{ top: 10, right: 15, left: -15, bottom: 5 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
            <XAxis
              type="number"
              dataKey="volatility"
              name="Volatility"
              unit="%"
              stroke="#64748b"
              tick={{ fill: "#64748b", fontSize: 11 }}
              domain={["auto", "auto"]}
            />
            <YAxis
              type="number"
              dataKey="return"
              name="Expected Return"
              unit="%"
              stroke="#64748b"
              tick={{ fill: "#64748b", fontSize: 11 }}
              domain={["auto", "auto"]}
            />
            <Tooltip
              cursor={{ strokeDasharray: "3 3" }}
              contentStyle={{
                backgroundColor: "#0f172a",
                borderColor: "#1e293b",
                borderRadius: "0.5rem",
                fontSize: "12px",
              }}
              formatter={(val: any, name: string, item: any) => {
                const payload = item.payload;
                if (name === "Expected Return") return [`${Number(val).toFixed(2)}%`, name];
                if (name === "Volatility") return [`${Number(val).toFixed(2)}% (Sharpe: ${payload.sharpe})`, name];
                return [val, name];
              }}
            />
            <Scatter name="Frontier" data={data} shape="circle">
              {data.map((entry, index) => (
                <Cell
                  key={`cell-${index}`}
                  fill={entry.color}
                  r={entry.isHighlighted ? 6 : 3.5}
                />
              ))}
            </Scatter>
          </ScatterChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
