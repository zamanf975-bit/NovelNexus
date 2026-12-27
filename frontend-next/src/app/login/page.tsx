"use client";

import { Suspense, useState, type FormEvent } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { GoogleButton, safeNextPath } from "@/components/google-button";
import { ErrorAlert } from "@/components/states";
import { useAuth } from "@/lib/auth";
import { friendlyError } from "@/lib/errors";

function LoginInner() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const { login } = useAuth();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    if (!email.trim() || !password) {
      setError("Enter your email and password.");
      return;
    }
    setBusy(true);
    setError(null);
    try {
      await login({ email: email.trim(), password });
      router.push(safeNextPath(searchParams.get("next")));
      router.refresh();
    } catch (err) {
      setError(friendlyError(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="mx-auto max-w-4xl">
      <div className="grid overflow-hidden rounded-2xl border border-soft bg-surface shadow-[var(--shadow)] md:grid-cols-[minmax(0,0.9fr)_minmax(0,1.1fr)]">
        <aside className="hidden flex-col justify-between bg-surface-2 p-8 md:flex">
          <div>
            <p className="font-editorial text-2xl text-ink">
              NOVEL<span className="text-accent">NEXUS</span>
            </p>
            <p className="eyebrow mt-8">Welcome back</p>
            <h1 className="mt-2 font-editorial text-3xl text-ink">
              Your reading universe is waiting.
            </h1>
            <p className="lede mt-3 text-sm">
              Pick up where you left off, revisit your library, and find the next story
              that fits your mood.
            </p>
          </div>
          <div className="mt-8 space-y-3 text-sm text-muted">
            <p>· Personalized recommendations from your saved preferences</p>
            <p>· A library with status, rating, chapters, and notes</p>
            <p>· Evidence-backed catalog matches with source records</p>
          </div>
        </aside>

        <div className="p-6 sm:p-8">
          <div className="mb-5 md:hidden">
            <p className="font-editorial text-2xl text-ink">
              NOVEL<span className="text-accent">NEXUS</span>
            </p>
            <h1 className="mt-1 font-editorial text-2xl text-ink">Sign in</h1>
            <p className="mt-1 text-sm text-muted">Welcome back to your reading universe.</p>
          </div>

          <GoogleButton />
          <p className="mt-2 text-center text-xs text-faint">
            You&apos;ll be redirected to Google to choose your account, then returned here securely.
          </p>

          <div className="my-5 flex items-center gap-3 text-xs text-faint">
            <span className="h-px flex-1 bg-soft" /> or with email{" "}
            <span className="h-px flex-1 bg-soft" />
          </div>

          <form onSubmit={onSubmit} className="space-y-3">
            <div>
              <label htmlFor="login-email" className="text-xs font-medium text-muted">
                Email
              </label>
              <input
                id="login-email"
                type="email"
                autoComplete="email"
                className="input mt-1"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
              />
            </div>
            <div>
              <label htmlFor="login-password" className="text-xs font-medium text-muted">
                Password
              </label>
              <input
                id="login-password"
                type="password"
                autoComplete="current-password"
                className="input mt-1"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
              />
            </div>
            <button type="submit" className="btn-primary w-full" disabled={busy}>
              {busy ? "Signing in…" : "Login"}
            </button>
            {error ? <ErrorAlert message={error} /> : null}
          </form>

          <p className="mt-5 text-center text-sm text-muted">
            No account yet?{" "}
            <Link href="/register" className="link-accent">
              Create one
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
}

export default function LoginPage() {
  return (
    <Suspense>
      <LoginInner />
    </Suspense>
  );
}