"use client";

import React from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  LayoutDashboard,
  PieChart,
  Activity,
  Sliders,
  TrendingUp,
  ReceiptText,
  Bell,
  Settings,
  ShieldCheck,
} from "lucide-react";

const navigationItems = [
  { name: "Overview", href: "/", icon: LayoutDashboard },
  { name: "Portfolio", href: "/portfolio", icon: PieChart },
  { name: "Risk Analytics", href: "/analytics", icon: Activity },
  { name: "Optimizer", href: "/optimizer", icon: Sliders },
  { name: "Monte Carlo", href: "/simulator", icon: TrendingUp },
  { name: "Transactions", href: "/transactions", icon: ReceiptText },
  { name: "Alerts & Risk Guard", href: "/alerts", icon: Bell },
  { name: "Settings", href: "/settings", icon: Settings },
];

export function Sidebar() {
  const pathname = usePathname();

  return (
    <aside className="w-64 bg-[#0c1222] border-r border-border flex flex-col justify-between shrink-0 min-h-screen">
      <div>
        {/* Brand Logo & Tagline */}
        <div className="h-16 px-6 flex items-center gap-3 border-b border-border">
          <div className="w-8 h-8 rounded-lg bg-gradient-to-tr from-cyan-600 to-primary flex items-center justify-center font-bold text-white shadow-lg shadow-cyan-900/30">
            Q
          </div>
          <div>
            <div className="font-bold tracking-tight text-white flex items-center gap-1 text-base">
              QUANT<span className="text-primary">FOLIO</span>
            </div>
            <div className="text-[10px] text-muted tracking-wider uppercase font-semibold">
              Portfolio Intelligence
            </div>
          </div>
        </div>

        {/* Navigation links */}
        <nav className="p-4 space-y-1.5">
          {navigationItems.map((item) => {
            const isActive = pathname === item.href;
            const Icon = item.icon;
            return (
              <Link
                key={item.name}
                href={item.href}
                className={`flex items-center gap-3 px-3.5 py-2.5 rounded-lg text-sm font-medium transition-all ${
                  isActive
                    ? "bg-primary/15 text-primary border border-primary/30 shadow-sm"
                    : "text-slate-400 hover:text-slate-200 hover:bg-slate-800/50"
                }`}
              >
                <Icon className={`w-4 h-4 ${isActive ? "text-primary" : "text-slate-400"}`} />
                {item.name}
              </Link>
            );
          })}
        </nav>
      </div>

      {/* Compliance / Disclaimer Footer */}
      <div className="p-4 border-t border-border/80">
        <div className="p-3 bg-slate-900/60 rounded-lg border border-border/60 text-[11px] text-slate-400 space-y-1.5">
          <div className="flex items-center gap-1.5 font-medium text-slate-300">
            <ShieldCheck className="w-3.5 h-3.5 text-profit" />
            <span>Analytical Engine</span>
          </div>
          <p className="text-[10px] leading-tight text-slate-500">
            Informational SaaS analytics. Does not constitute personal investment advice.
          </p>
        </div>
      </div>
    </aside>
  );
}
