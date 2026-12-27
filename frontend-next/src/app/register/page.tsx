"use client";

import { Suspense, useState, type FormEvent } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { GoogleButton, safeNextPath } from "@/components/google-button";
import { ErrorAlert } from "@/components/states";
import { useAuth } from "@/lib/auth";
import { friendlyError } from "@/lib/errors";

function RegisterInner() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const { register } = useAuth();
  const [username, setUsername] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    if (!username.trim() || !email.trim() || !password) {
      setError("Complete all fields.");
      return;
    }
    // Mirror backend schema limits (backend/schemas/auth.py) for early feedback;
    // the server remains the authority.
    if (username.trim().length < 3 || username.trim().length > 50) {
      setError("Username must be 3–50 characters.");
      return;
    }
    if (password.length < 8 || password.length > 128) {
      setError("Password must be 8–128 characters.");
      return;
    }
    setBusy(true);
    setError(null);
    try {
      await register({ username: username.trim(), email: email.trim(), password });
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
            <p className="eyebrow mt-8">Start reading</p>
            <h1 className="mt-2 font-editorial text-3xl text-ink">
              Build a personal reading universe.
            </h1>
            <p className="lede mt-3 text-sm">
              Create an account to save books, track your reading, and get recommendations
              shaped around your taste.
            </p>
          </div>
          <div className="mt-8 space-y-3 text-sm text-muted">
            <p>· A shelf for every stage of your reading</p>
            <p>· Personal ratings, notes, and progress</p>
            <p>· Recommendations with reasons and evidence</p>
          </div>
        </aside>

        <div className="p-6 sm:p-8">
          <div className="mb-5 md:hidden">
            <p className="font-editorial text-2xl text-ink">
              NOVEL<span className="text-accent">NEXUS</span>
            </p>
            <h1 className="mt-1 font-editorial text-2xl text-ink">Create account</h1>
            <p className="mt-1 text-sm text-muted">Start building your personal reading universe.</p>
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
              <label htmlFor="register-username" className="text-xs font-medium text-muted">
                Username
              </label>
              <input
                id="register-username"
                autoComplete="username"
                className="input mt-1"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
              />
            </div>
            <div>
              <label htmlFor="register-email" className="text-xs font-medium text-muted">
                Email
              </label>
              <input
                id="register-email"
                type="email"
                autoComplete="email"
                className="input mt-1"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
              />
            </div>
            <div>
              <label htmlFor="register-password" className="text-xs font-medium text-muted">
                Password
              </label>
              <input
                id="register-password"
                type="password"
                autoComplete="new-password"
                className="input mt-1"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
              />
              <p className="mt-1 text-xs text-faint">8–128 characters.</p>
            </div>
            <button type="submit" className="btn-primary w-full" disabled={busy}>
              {busy ? "Creating account…" : "Create account"}
            </button>
            {error ? <ErrorAlert message={error} /> : null}
          </form>

          <p className="mt-5 text-center text-sm text-muted">
            Already have an account?{" "}
            <Link href="/login" className="link-accent">
              Sign in
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
}

export default function RegisterPage() {
  return (
    <Suspense>
      <RegisterInner />
    </Suspense>
  );
}