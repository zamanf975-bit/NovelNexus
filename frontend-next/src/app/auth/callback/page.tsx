"use client";

import { Suspense, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { ErrorAlert, LoadingBlock } from "@/components/states";
import { useAuth } from "@/lib/auth";
import { friendlyError } from "@/lib/errors";

/**
 * Google OAuth return page.
 *
 * The backend redirects here with either ?sess=<one-time-code> (success) or
 * ?gauth_error=... (state/invalid failures), exactly as it does for
 * Streamlit. The code is exchanged once via POST /auth/google/session; the
 * JWT itself never appears in the URL. The query string is stripped from
 * the address bar immediately so a refresh cannot replay the code.
 */
function CallbackInner() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const { completeGoogleSession } = useAuth();
  const started = useRef(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (started.current) return;
    const code = searchParams.get("sess");
    const gauthError = searchParams.get("gauth_error");
    // Strip sensitive one-time parameters from the URL right away.
    window.history.replaceState({}, "", "/auth/callback");
    if (gauthError) {
      started.current = true;
      setError("Google sign-in was cancelled or could not be verified.");
      return;
    }
    if (!code) {
      started.current = true;
      setError("Google sign-in could not be completed. Please try again.");
      return;
    }
    started.current = true;
    (async () => {
      try {
        await completeGoogleSession(code);
        router.replace("/");
        router.refresh();
      } catch (err) {
        setError(friendlyError(err) || "Google sign-in could not be completed. Please try again.");
      }
    })();
  }, [searchParams, completeGoogleSession, router]);

  return (
    <div className="mx-auto max-w-md">
      <div className="card-flat p-8 text-center">
        <p className="font-editorial text-2xl text-ink">
          NOVEL<span className="text-accent">NEXUS</span>
        </p>
        {error ? (
          <div className="mt-5 space-y-4">
            <ErrorAlert message={error} />
            <p className="text-sm text-muted">
              <Link href="/login" className="link-accent">
                Back to sign in
              </Link>
            </p>
          </div>
        ) : (
          <div className="mt-5">
            <LoadingBlock label="Completing Google sign-in…" />
          </div>
        )}
      </div>
    </div>
  );
}

export default function AuthCallbackPage() {
  return (
    <Suspense fallback={<LoadingBlock label="Completing Google sign-in…" />}>
      <CallbackInner />
    </Suspense>
  );
}