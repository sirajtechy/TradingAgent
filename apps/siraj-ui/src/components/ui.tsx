import { Link } from "react-router-dom";
import type { ReactNode } from "react";

export function Card({ children, className = "" }: { children: ReactNode; className?: string }) {
  return (
    <div className={`rounded-xl border border-[var(--border)] bg-[var(--bg-card)] p-5 ${className}`}>
      {children}
    </div>
  );
}

export function PageHeader({
  title,
  description,
  actions,
}: {
  title: string;
  description?: string;
  actions?: ReactNode;
}) {
  return (
    <header className="flex flex-wrap items-start justify-between gap-4 mb-8">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">{title}</h1>
        {description && <p className="text-sm text-[var(--text-dim)] mt-1 max-w-2xl">{description}</p>}
      </div>
      {actions}
    </header>
  );
}

export function SignalPill({ signal }: { signal?: string | null }) {
  const s = (signal || "").toUpperCase();
  const cls =
    s === "BUY"
      ? "bg-emerald-500/20 text-emerald-300 border-emerald-500/40"
      : s === "WATCH"
        ? "bg-amber-500/20 text-amber-300 border-amber-500/40"
        : "bg-zinc-500/20 text-zinc-400 border-zinc-500/40";
  return (
    <span className={`inline-flex px-2 py-0.5 rounded-full text-xs font-medium border ${cls}`}>{s || "—"}</span>
  );
}

export function SectionLabel({ children }: { children: ReactNode }) {
  return (
    <h2 className="text-xs uppercase tracking-widest text-[var(--text-dim)] mb-3 flex items-center gap-2">
      {children}
    </h2>
  );
}

export function BtnPrimary({
  children,
  onClick,
  disabled,
}: {
  children: ReactNode;
  onClick?: () => void;
  disabled?: boolean;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      disabled={disabled}
      className="inline-flex items-center gap-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 disabled:opacity-50 px-4 py-2 text-sm font-medium text-white transition-colors"
    >
      {children}
    </button>
  );
}

export function BtnDanger({
  children,
  onClick,
  disabled,
}: {
  children: ReactNode;
  onClick?: () => void;
  disabled?: boolean;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      disabled={disabled}
      className="inline-flex items-center gap-2 rounded-lg bg-red-600/90 hover:bg-red-500 disabled:opacity-50 px-4 py-2 text-sm font-medium text-white transition-colors"
    >
      {children}
    </button>
  );
}

export function ExternalLink({ href, children }: { href: string; children: ReactNode }) {
  return (
    <a href={href} target="_blank" rel="noreferrer" className="text-xs text-emerald-400 hover:underline">
      {children}
    </a>
  );
}

export function InternalLink({ to, children }: { to: string; children: ReactNode }) {
  return (
    <Link to={to} className="text-emerald-400 hover:underline text-sm">
      {children}
    </Link>
  );
}
