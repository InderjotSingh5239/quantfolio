"use client";

import React, { Suspense, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { AuthFormShell } from "@/components/auth/AuthFormShell";
import { authService } from "@/services/auth";
import { friendlyError } from "@/lib/utils";

function ResetPasswordForm() {
  const params = useSearchParams();
  const tokenFromLink = params.get("token") || "";
  const [email, setEmail] = useState("");
  const [token, setToken] = useState(tokenFromLink);
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [info, setInfo] = useState<string | null>(null);
  const [pending, setPending] = useState(false);

  const requestLink = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setPending(true);
    try {
      await authService.requestPasswordReset(email);
      setInfo("If that account exists, a reset email was sent.");
    } catch (err) {
      setError(friendlyError(err));
    } finally {
      setPending(false);
    }
  };

  const confirmReset = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setPending(true);
    try {
      await authService.resetPassword(token, password);
      setInfo("Password updated. You can sign in now.");
    } catch (err) {
      setError(friendlyError(err));
    } finally {
      setPending(false);
    }
  };

  return (
    <AuthFormShell title="Reset password" subtitle="Request a link, or paste the token from your email.">
      {!tokenFromLink && (
        <form onSubmit={requestLink} className="space-y-3">
          <input
            type="email"
            required
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="Email"
            className="w-full bg-slate-900 text-sm text-slate-200 px-3 py-2 rounded-lg border border-border"
          />
          <button
            type="submit"
            disabled={pending}
            className="w-full py-2 rounded-lg bg-slate-800 text-slate-100 text-sm font-semibold border border-border disabled:opacity-60"
          >
            {pending ? "Sending..." : "Send reset email"}
          </button>
        </form>
      )}
      <form onSubmit={confirmReset} className="space-y-3">
        <input
          type="text"
          required
          value={token}
          onChange={(e) => setToken(e.target.value)}
          placeholder="Reset token"
          className="w-full bg-slate-900 text-sm text-slate-200 px-3 py-2 rounded-lg border border-border"
        />
        <input
          type="password"
          required
          minLength={8}
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          placeholder="New password"
          className="w-full bg-slate-900 text-sm text-slate-200 px-3 py-2 rounded-lg border border-border"
        />
        {error && <p className="text-xs text-rose-400">{error}</p>}
        {info && <p className="text-xs text-emerald-400">{info}</p>}
        <button
          type="submit"
          disabled={pending}
          className="w-full py-2 rounded-lg bg-primary text-white text-sm font-semibold disabled:opacity-60"
        >
          {pending ? "Updating..." : "Update password"}
        </button>
      </form>
      <p className="text-xs text-slate-400">
        <Link className="text-primary" href="/login">
          Back to sign in
        </Link>
      </p>
    </AuthFormShell>
  );
}

export default function ResetPasswordPage() {
  return (
    <Suspense>
      <ResetPasswordForm />
    </Suspense>
  );
}
