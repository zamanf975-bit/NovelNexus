import type { ReactNode } from "react";

export function LoadingBlock({ label = "Loading…" }: { label?: string }) {
  return (
    <div className="flex items-center gap-3 py-10 text-muted" role="status">
      <span
        className="inline-block h-5 w-5 animate-spin rounded-full border-2 border-[var(--border)] border-t-[var(--accent)]"
        aria-hidden="true"
      />
      <span>{label}</span>
    </div>
  );
}

export function LoadingBar({ label = "Loading…" }: { label?: string }) {
  return (
    <div className="my-2" role="status" aria-live="polite">
      <div className="progress" aria-hidden="true">
        <span />
      </div>
      {label ? <p className="mt-2 text-sm text-muted">{label}</p> : null}
    </div>
  );
}

export function EmptyState({
  title,
  detail,
  action,
}: {
  title: string;
  detail?: string;
  action?: ReactNode;
}) {
  return (
    <div className="rounded-xl border border-dashed border-[var(--border-strong)] bg-surface px-6 py-10 text-center">
      <p className="text-base font-semibold text-ink">{title}</p>
      {detail ? <p className="mt-1 text-sm text-muted">{detail}</p> : null}
      {action ? <div className="mt-4">{action}</div> : null}
    </div>
  );
}

export function ErrorAlert({ message }: { message: string }) {
  return (
    <div
      role="alert"
      className="rounded-lg border border-[var(--danger-border)] bg-danger-soft px-4 py-3 text-sm text-danger"
    >
      {message}
    </div>
  );
}

export function Notice({ children }: { children: ReactNode }) {
  return (
    <div className="rounded-lg border border-soft bg-surface-2 px-4 py-3 text-sm text-muted">
      {children}
    </div>
  );
}