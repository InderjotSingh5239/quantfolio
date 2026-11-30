"use client";

import React, { Suspense, useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { AuthFormShell } from "@/components/auth/AuthFormShell";
import { authService } from "@/services/auth";
import { friendlyError } from "@/lib/utils";

function VerifyEmailForm() {
  const router = useRouter();
  const params = useSearchParams();
  const [email, setEmail] = useState(params.get("email") || "");
  const [code, setCode] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [info, setInfo] = useState<string | null>(null);
  const [pending, setPending] = useState(false);

  const onSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setPending(true);
    try {
      await authService.verifyEmail(email, code);
      router.replace("/");
    } catch (err) {
      setError(friendlyError(err));
    } finally {
      setPending(false);
    }
  };

  const onResend = async () => {
    setError(null);
    setInfo(null);
    try {
      await authService.resendVerification(email);
      setInfo("If that account is unverified, a new code was sent.");
    } catch (err) {
      setError(friendlyError(err));
    }
  };

  return (
    <AuthFormShell title="Verify email" subtitle="Enter the 6-digit code from your inbox.">
      <form onSubmit={onSubmit} className="space-y-3">
        <input
          type="email"
          required
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          placeholder="Email"
          className="w-full bg-slate-900 text-sm text-slate-200 px-3 py-2 rounded-lg border border-border"
        />
        <input
          type="text"
          required
          minLength={6}
          maxLength={6}
          value={code}
          onChange={(e) => setCode(e.target.value)}
          placeholder="6-digit code"
          className="w-full bg-slate-900 text-sm text-slate-200 px-3 py-2 rounded-lg border border-border"
        />
        {error && <p className="text-xs text-rose-400">{error}</p>}
        {info && <p className="text-xs text-emerald-400">{info}</p>}
        <button
          type="submit"
          disabled={pending}
          className="w-full py-2 rounded-lg bg-primary text-white text-sm font-semibold disabled:opacity-60"
        >
          {pending ? "Verifying..." : "Verify and continue"}
        </button>
      </form>
      <button type="button" onClick={onResend} className="text-xs text-primary">
        Resend code
      </button>
      <p className="text-xs text-slate-400">
        <Link className="text-primary" href="/login">
          Back to sign in
        </Link>
      </p>
    </AuthFormShell>
  );
}

export default function VerifyEmailPage() {
  return (
    <Suspense>
      <VerifyEmailForm />
    </Suspense>
  );
}
