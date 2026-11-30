"use client";

import React from "react";
import {
  ResponsiveContainer,
  LineChart,
  Line,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  Legend,
} from "recharts";
import { formatCurrency, formatPercent } from "@/lib/utils";

interface EquityCurveChartProps {
  data: { date: string; value: number; return: number }[];
  benchmarkData?: { date: string; return: number }[];
  benchmarkSymbol?: string;
}

export function EquityCurveChart({
  data,
  benchmarkData = [],
  benchmarkSymbol = "SPY",
}: EquityCurveChartProps) {
  if (!data || data.length === 0) {
    return (
      <div className="h-72 flex items-center justify-center text-slate-500 text-sm">
        No equity curve data available. Record your first transaction to generate performance history.
      </div>
    );
  }

  // Merge portfolio and benchmark return percentage
  const chartData = data.map((d, i) => {
    const bm = benchmarkData[i];
    return {
      date: d.date.slice(5), // MM-DD
      portfolioReturn: d.return,
      portfolioValue: d.value,
      benchmarkReturn: bm ? bm.return : undefined,
    };
  });

  return (
    <div className="h-72 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={chartData} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" vertical={false} />
          <XAxis dataKey="date" stroke="#64748b" tick={{ fill: "#64748b", fontSize: 11 }} />
          <YAxis
            stroke="#64748b"
            tick={{ fill: "#64748b", fontSize: 11 }}
            tickFormatter={(val) => `${val > 0 ? "+" : ""}${val.toFixed(0)}%`}
          />
          <Tooltip
            contentStyle={{
              backgroundColor: "#0f172a",
              borderColor: "#1e293b",
              borderRadius: "0.5rem",
              fontSize: "12px",
            }}
            formatter={(val: any, name: string) => {
              if (name === "Portfolio Return") return [formatPercent(Number(val)), name];
              if (name === `${benchmarkSymbol} Return`) return [formatPercent(Number(val)), name];
              return [val, name];
            }}
          />
          <Legend wrapperStyle={{ fontSize: "12px", paddingTop: "8px" }} />
          <Line
            type="monotone"
            dataKey="portfolioReturn"
            name="Portfolio Return"
            stroke="#0ea5e9"
            strokeWidth={2.5}
            dot={false}
            activeDot={{ r: 5, fill: "#0ea5e9" }}
          />
          {benchmarkData.length > 0 && (
            <Line
              type="monotone"
              dataKey="benchmarkReturn"
              name={`${benchmarkSymbol} Return`}
              stroke="#64748b"
              strokeWidth={1.5}
              strokeDasharray="4 4"
              dot={false}
            />
          )}
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
