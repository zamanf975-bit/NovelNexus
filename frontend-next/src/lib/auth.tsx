"use client";

/**
 * Authentication context preserving the existing FastAPI contract:
 * POST /auth/login|register -> {access_token, token_type:"bearer"},
 * Authorization: Bearer <token> on every protected call, GET /auth/me
 * validates the session. Google OAuth uses the backend Authorization Code
 * flow (GET /auth/google/authorize) and the one-time session-code exchange
 * (POST /auth/google/session) — state validation stays entirely server-side.
 *
 * Token storage: localStorage. Unlike the Streamlit server (which proxies
 * API calls and hides the JWT behind an opaque URL session id), a browser
 * Next.js app calls the API directly and must present the bearer token, so
 * it is kept client-side and never placed in URLs, logs, or markup.
 * Validation via /auth/me on restore mirrors Streamlit's restore_token():
 * an invalid/expired token is discarded and the user lands signed out.
 */

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useRef,
  useState,
  type ReactNode,
} from "react";
import { api } from "./api";
import { ApiError } from "./errors";
import type { LoginRequest, RegisterRequest, UserResponse } from "./types";

export const TOKEN_KEY = "novelnexus.access_token";

export interface StorageLike {
  getItem: (key: string) => string | null;
  setItem: (key: string, value: string) => void;
  removeItem: (key: string) => void;
}

function defaultStorage(): StorageLike | null {
  if (typeof window === "undefined") return null;
  try {
    return window.localStorage;
  } catch {
    return null;
  }
}

export function readStoredToken(storage: StorageLike | null = defaultStorage()): string | null {
  try {
    return storage?.getItem(TOKEN_KEY) ?? null;
  } catch {
    return null;
  }
}

export function writeStoredToken(token: string, storage: StorageLike | null = defaultStorage()): void {
  try {
    storage?.setItem(TOKEN_KEY, token);
  } catch {
    /* storage unavailable (private mode): session simply won't persist */
  }
}

export function clearStoredToken(storage: StorageLike | null = defaultStorage()): void {
  try {
    storage?.removeItem(TOKEN_KEY);
  } catch {
    /* ignore */
  }
}

type AuthStatus = "loading" | "authenticated" | "anonymous";

interface AuthContextValue {
  user: UserResponse | null;
  token: string | null;
  status: AuthStatus;
  login: (data: LoginRequest) => Promise<UserResponse>;
  register: (data: RegisterRequest) => Promise<UserResponse>;
  completeGoogleSession: (code: string) => Promise<UserResponse>;
  logout: () => void;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within <AuthProvider>");
  return ctx;
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<UserResponse | null>(null);
  const [token, setToken] = useState<string | null>(null);
  const [status, setStatus] = useState<AuthStatus>("loading");
  const googleInFlight = useRef<Map<string, Promise<UserResponse>>>(new Map());

  const applyToken = useCallback(async (accessToken: string): Promise<UserResponse> => {
    const me = await api.me(accessToken);
    writeStoredToken(accessToken);
    setToken(accessToken);
    setUser(me);
    setStatus("authenticated");
    return me;
  }, []);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      const stored = readStoredToken();
      if (!stored) {
        if (!cancelled) setStatus("anonymous");
        return;
      }
      try {
        const me = await api.me(stored);
        if (cancelled) return;
        setToken(stored);
        setUser(me);
        setStatus("authenticated");
      } catch (err) {
        // Mirror Streamlit restore_token(): invalid/expired session is destroyed.
        if (cancelled) return;
        if (err instanceof ApiError && err.kind === "not-configured") {
          setStatus("anonymous");
          return;
        }
        clearStoredToken();
        setStatus("anonymous");
      }
    })();
    return () => {
      cancelled = true;
    };
  }, []);

  const login = useCallback(
    async (data: LoginRequest): Promise<UserResponse> => {
      const { access_token } = await api.login(data);
      return applyToken(access_token);
    },
    [applyToken],
  );

  const register = useCallback(
    async (data: RegisterRequest): Promise<UserResponse> => {
      // Mirror Streamlit registration: create account, then immediately log in.
      await api.register(data);
      const { access_token } = await api.login({ email: data.email, password: data.password });
      return applyToken(access_token);
    },
    [applyToken],
  );

  const completeGoogleSession = useCallback(
    (code: string): Promise<UserResponse> => {
      // The one-time code is single-use server-side; dedupe concurrent calls
      // (React StrictMode double effects in development) per code value.
      const existing = googleInFlight.current.get(code);
      if (existing) return existing;
      const promise = (async () => {
        const { access_token } = await api.googleSession(code);
        return applyToken(access_token);
      })().finally(() => {
        googleInFlight.current.delete(code);
      });
      googleInFlight.current.set(code, promise);
      return promise;
    },
    [applyToken],
  );

  const logout = useCallback(() => {
    clearStoredToken();
    setToken(null);
    setUser(null);
    setStatus("anonymous");
  }, []);

  return (
    <AuthContext.Provider value={{ user, token, status, login, register, completeGoogleSession, logout }}>
      {children}
    </AuthContext.Provider>
  );
}
