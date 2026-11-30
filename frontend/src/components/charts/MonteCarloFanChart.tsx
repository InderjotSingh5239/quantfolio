"use client";

import React from "react";
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  Line,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  Legend,
} from "recharts";
import { formatCurrency } from "@/lib/utils";

interface MonteCarloFanChartProps {
  fanChart: {
    days: number[];
    percentile_5: number[];
    percentile_25: number[];
    percentile_50: number[];
    percentile_75: number[];
    percentile_95: number[];
  };
}

export function MonteCarloFanChart({ fanChart }: MonteCarloFanChartProps) {
  if (!fanChart || !fanChart.days || fanChart.days.length === 0) {
    return (
      <div className="h-72 flex items-center justify-center text-slate-500 text-sm">
        Run simulation to generate Monte Carlo trajectory fan chart.
      </div>
    );
  }

  const chartData = fanChart.days.map((day, i) => ({
    day: `D${day}`,
    p5: fanChart.percentile_5[i],
    p25: fanChart.percentile_25[i],
    p50: fanChart.percentile_50[i],
    p75: fanChart.percentile_75[i],
    p95: fanChart.percentile_95[i],
  }));

  return (
    <div className="h-72 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <AreaChart data={chartData} margin={{ top: 10, right: 15, left: 10, bottom: 0 }}>
          <defs>
            <linearGradient id="fan90" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor="#0ea5e9" stopOpacity={0.15} />
              <stop offset="95%" stopColor="#0ea5e9" stopOpacity={0.05} />
            </linearGradient>
            <linearGradient id="fan50" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor="#10b981" stopOpacity={0.25} />
              <stop offset="95%" stopColor="#10b981" stopOpacity={0.1} />
            </linearGradient>
          </defs>
          <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" vertical={false} />
          <XAxis dataKey="day" stroke="#64748b" tick={{ fill: "#64748b", fontSize: 11 }} />
          <YAxis
            stroke="#64748b"
            tick={{ fill: "#64748b", fontSize: 11 }}
            tickFormatter={(val) => `$${(val / 1000).toFixed(0)}k`}
          />
          <Tooltip
            contentStyle={{
              backgroundColor: "#0f172a",
              borderColor: "#1e293b",
              borderRadius: "0.5rem",
              fontSize: "12px",
            }}
            formatter={(val: any, name: string) => [formatCurrency(Number(val)), name]}
          />
          <Legend wrapperStyle={{ fontSize: "11px", paddingTop: "6px" }} />
          <Area
            type="monotone"
            dataKey="p95"
            name="95th Percentile (Optimistic)"
            stroke="#0ea5e9"
            strokeWidth={1}
            fill="url(#fan90)"
          />
          <Area
            type="monotone"
            dataKey="p75"
            name="75th Percentile"
            stroke="#38bdf8"
            strokeWidth={1}
            fill="url(#fan50)"
          />
          <Line
            type="monotone"
            dataKey="p50"
            name="Median Path (50th %)"
            stroke="#10b981"
            strokeWidth={2.5}
            dot={false}
          />
          <Area
            type="monotone"
            dataKey="p25"
            name="25th Percentile"
            stroke="#f59e0b"
            strokeWidth={1}
            fill="none"
          />
          <Line
            type="monotone"
            dataKey="p5"
            name="5th Percentile (Worst 5%)"
            stroke="#f43f5e"
            strokeWidth={1.5}
            strokeDasharray="3 3"
            dot={false}
          />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}
