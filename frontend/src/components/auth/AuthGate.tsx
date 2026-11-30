"use client";

import React, { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { getAccessToken } from "@/services/api";
import { authService } from "@/services/auth";

export function AuthGate({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const [ready, setReady] = useState(false);

  useEffect(() => {
    let cancelled = false;
    const run = async () => {
      if (!getAccessToken()) {
        router.replace("/login");
        return;
      }
      try {
        const me = await authService.me();
        if (!cancelled && !me.email_verified) {
          router.replace(`/verify-email?email=${encodeURIComponent(me.email)}`);
          return;
        }
        if (!cancelled) setReady(true);
      } catch {
        authService.logout();
        router.replace("/login");
      }
    };
    void run();
    return () => {
      cancelled = true;
    };
  }, [router]);

  if (!ready) {
    return (
      <div className="min-h-screen bg-background flex items-center justify-center text-xs text-slate-400">
        Checking session...
      </div>
    );
  }

  return <>{children}</>;
}
