"use client";

import React from "react";
import Link from "next/link";

export function AuthFormShell({
  title,
  subtitle,
  children,
}: {
  title: string;
  subtitle?: string;
  children: React.ReactNode;
}) {
  return (
    <div className="min-h-screen bg-background flex items-center justify-center p-6">
      <div className="w-full max-w-md bg-card border border-border rounded-xl p-6 shadow-sm space-y-5">
        <div>
          <Link href="/" className="text-xs font-semibold text-primary tracking-wide uppercase">
            Quantfolio
          </Link>
          <h1 className="text-xl font-bold text-white mt-2">{title}</h1>
          {subtitle && <p className="text-xs text-slate-400 mt-1">{subtitle}</p>}
        </div>
        {children}
      </div>
    </div>
  );
}
