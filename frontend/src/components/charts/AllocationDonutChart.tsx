"use client";

import React from "react";
import { ResponsiveContainer, PieChart, Pie, Cell, Tooltip } from "recharts";
import { formatCurrency, formatPercent } from "@/lib/utils";

const COLORS = [
  "#0ea5e9", // Sky
  "#10b981", // Emerald
  "#f59e0b", // Amber
  "#8b5cf6", // Purple
  "#ec4899", // Pink
  "#06b6d4", // Cyan
  "#6366f1", // Indigo
  "#64748b", // Slate (Cash)
];

interface AllocationDonutChartProps {
  data: { symbol: string; value: number; weight: number }[];
}

export function AllocationDonutChart({ data }: AllocationDonutChartProps) {
  if (!data || data.length === 0) {
    return (
      <div className="h-64 flex items-center justify-center text-slate-500 text-sm">
        No asset allocations to display.
      </div>
    );
  }

  return (
    <div className="flex flex-col sm:flex-row items-center justify-between gap-4 h-64">
      <div className="h-full w-full sm:w-1/2">
        <ResponsiveContainer width="100%" height="100%">
          <PieChart>
            <Pie
              data={data}
              dataKey="value"
              nameKey="symbol"
              cx="50%"
              cy="50%"
              innerRadius={55}
              outerRadius={80}
              paddingAngle={2}
            >
              {data.map((_, index) => (
                <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
              ))}
            </Pie>
            <Tooltip
              contentStyle={{
                backgroundColor: "#0f172a",
                borderColor: "#1e293b",
                borderRadius: "0.5rem",
                fontSize: "12px",
              }}
              formatter={(val: any) => [formatCurrency(Number(val)), "Market Value"]}
            />
          </PieChart>
        </ResponsiveContainer>
      </div>

      {/* Breakdown Legend List */}
      <div className="w-full sm:w-1/2 space-y-1.5 overflow-y-auto max-h-56 pr-2">
        {data.map((item, index) => (
          <div key={item.symbol} className="flex items-center justify-between text-xs py-1 border-b border-border/30 last:border-0">
            <div className="flex items-center gap-2">
              <span
                className="w-2.5 h-2.5 rounded-full shrink-0"
                style={{ backgroundColor: COLORS[index % COLORS.length] }}
              />
              <span className="font-semibold text-slate-200">{item.symbol}</span>
            </div>
            <div className="flex items-center gap-3">
              <span className="text-slate-400 font-mono">{formatCurrency(item.value)}</span>
              <span className="font-semibold text-slate-200 w-12 text-right">
                {item.weight.toFixed(1)}%
              </span>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
