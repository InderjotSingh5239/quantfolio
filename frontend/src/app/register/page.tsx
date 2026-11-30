"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { AuthFormShell } from "@/components/auth/AuthFormShell";
import { authService } from "@/services/auth";
import { friendlyError } from "@/lib/utils";

export default function RegisterPage() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [pending, setPending] = useState(false);

  const onSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setPending(true);
    try {
      await authService.register(email, password);
      router.push(`/verify-email?email=${encodeURIComponent(email)}`);
    } catch (err) {
      setError(friendlyError(err));
    } finally {
      setPending(false);
    }
  };

  return (
    <AuthFormShell title="Create account" subtitle="We will email a 6-digit verification code. Sign-in is blocked until you verify.">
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
          type="password"
          required
          minLength={8}
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          placeholder="Password (8+ characters)"
          className="w-full bg-slate-900 text-sm text-slate-200 px-3 py-2 rounded-lg border border-border"
        />
        {error && <p className="text-xs text-rose-400">{error}</p>}
        <button
          type="submit"
          disabled={pending}
          className="w-full py-2 rounded-lg bg-primary text-white text-sm font-semibold disabled:opacity-60"
        >
          {pending ? "Creating..." : "Create account"}
        </button>
      </form>
      <p className="text-xs text-slate-400">
        Already registered?{" "}
        <Link className="text-primary" href="/login">
          Sign in
        </Link>
      </p>
    </AuthFormShell>
  );
}
