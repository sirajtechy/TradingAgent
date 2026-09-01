"use client";

import Link from "next/link";
import { useCallback, useEffect, useMemo, useState } from "react";
import { ArrowLeft, RefreshCw, ShieldAlert } from "lucide-react";
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

type Stats = {
  trades: number;
  wins: number;
  losses: number;
  win_rate_pct: number | null;
  avg_return_pct: number | null;
  median_return_pct: number | null;
  avg_win_pct: number | null;
  avg_loss_pct: number | null;
  payoff_ratio: number | null;
  expectancy_pct: number | null;
  expectancy_r: number | null;
  profit_factor: number | null;
  avg_holding_days: number | null;
  avg_mae_pct: number | null;
  avg_mfe_pct: number | null;
  max_consecutive_losses: number;
  max_consecutive_wins: number;
};

type EquityPoint = {
  entry_date: string | null;
  exit_date: string | null;
  ticker: string;
  r_multiple: number | null;
  equity: number;
  drawdown_pct: number;
};

type Report = {
  ok: boolean;
  error?: string;
  expectedPath?: string;
  reportPath?: string;
  available?: string[];
  meta?: {
    generated_at?: string;
    date_from?: string;
    date_to?: string;
    signals_filter?: string[];
    sources_scanned?: number;
    signals_reconciled?: number;
    skipped_immature?: number;
    bars_source?: string;
    no_lookahead_statement?: string;
  };
  assumptions?: Record<string, string | number>;
  signals_total?: number;
  trades_filled?: number;
  trades_unfilled?: number;
  unfilled_reasons?: Record<string, number>;
  overall?: Stats;
  verdict?: { label: string; reasons: string[]; note?: string };
  equity?: {
    risk_per_trade_pct: number;
    end_equity: number;
    total_return_pct: number;
    max_drawdown_pct: number;
    points: EquityPoint[];
  };
  by_exit_reason?: Record<string, Stats>;
  by_sector?: Record<string, Stats>;
  by_phoenix_score?: Record<string, Stats>;
  by_chase_risk?: Record<string, Stats>;
  by_signal_date?: Record<string, Stats>;
  by_stop_source?: Record<string, Stats>;
};

const fmt = (v: number | null | undefined, nd = 2, suffix = "") =>
  v === null || v === undefined || Number.isNaN(v) ? "—" : `${v.toFixed(nd)}${suffix}`;

const VERDICT_STYLE: Record<string, string> = {
  edge_candidate: "border-emerald-500/40 bg-emerald-500/10 text-emerald-200",
  insufficient_sample: "border-amber-500/40 bg-amber-500/10 text-amber-200",
  no_edge_at_these_assumptions: "border-rose-500/40 bg-rose-500/10 text-rose-200",
};

function BreakdownTable({ title, data }: { title: string; data?: Record<string, Stats> }) {
  const rows = Object.entries(data ?? {});
  if (!rows.length) return null;
  return (
    <div className="rounded-lg border border-[var(--border)] bg-[var(--bg-card)] overflow-hidden">
      <div className="px-4 py-2 text-sm font-medium border-b border-[var(--border)]">{title}</div>
      <table className="w-full text-xs">
        <thead className="text-[var(--text-dim)]">
          <tr>
            <th className="text-left px-4 py-2">Bucket</th>
            <th className="text-right px-2 py-2">n</th>
            <th className="text-right px-2 py-2">Win %</th>
            <th className="text-right px-2 py-2">Exp %</th>
            <th className="text-right px-2 py-2">Exp R</th>
            <th className="text-right px-4 py-2">PF</th>
          </tr>
        </thead>
        <tbody>
          {rows.map(([k, s]) => (
            <tr key={k} className="border-t border-[var(--border)]/60">
              <td className="px-4 py-1.5 font-mono">{k}</td>
              <td className="text-right px-2 py-1.5">{s.trades}</td>
              <td className="text-right px-2 py-1.5">{fmt(s.win_rate_pct, 1)}</td>
              <td
                className={`text-right px-2 py-1.5 ${
                  (s.expectancy_pct ?? 0) >= 0 ? "text-emerald-300" : "text-rose-300"
                }`}
              >
                {fmt(s.expectancy_pct)}
              </td>
              <td className="text-right px-2 py-1.5">{fmt(s.expectancy_r)}</td>
              <td className="text-right px-4 py-1.5">{fmt(s.profit_factor)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export default function ResearchPnlPage() {
  const [doc, setDoc] = useState<Report | null>(null);
  const [loading, setLoading] = useState(true);
  const [err, setErr] = useState<string | null>(null);
  const [available, setAvailable] = useState<string[]>([]);
  const [file, setFile] = useState<string>("");
  const [reloadKey, setReloadKey] = useState(0);

  useEffect(() => {
    let cancelled = false;
    const qs = file ? `?file=${encodeURIComponent(file)}` : "";
    fetch(`/api/research/pnl${qs}`)
      .then(async (r) => {
        const d = (await r.json()) as Report;
        if (cancelled) return;
        const avail = d.available ?? [];
        setAvailable(avail);
        if (!r.ok || !d.ok) {
          if (file && !avail.includes(file)) {
            setFile("");
            return;
          }
          throw new Error(d.error || "Failed to load");
        }
        setDoc(d);
        setErr(null);
      })
      .catch((e) => {
        if (cancelled) return;
        setDoc(null);
        setErr(e instanceof Error ? e.message : "Failed to load");
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [file, reloadKey]);

  const refresh = useCallback(() => {
    setLoading(true);
    setReloadKey((k) => k + 1);
  }, []);

  const selectFile = useCallback((f: string) => {
    setLoading(true);
    setFile(f);
  }, []);

  const o = doc?.overall;
  const v = doc?.verdict;
  const eq = doc?.equity;
  const chart = useMemo(
    () =>
      (eq?.points ?? []).map((p, i) => ({
        i: i + 1,
        date: p.exit_date ?? p.entry_date ?? "",
        equity: p.equity,
        drawdown: -p.drawdown_pct,
        ticker: p.ticker,
      })),
    [eq],
  );

  const cards = o
    ? [
        { label: "Filled trades", value: `${doc?.trades_filled ?? 0} / ${doc?.signals_total ?? 0}` },
        { label: "Win rate", value: fmt(o.win_rate_pct, 1, "%") },
        { label: "Expectancy", value: fmt(o.expectancy_r, 2, "R"), sub: fmt(o.expectancy_pct, 2, "% / trade") },
        { label: "Profit factor", value: fmt(o.profit_factor) },
        { label: "Payoff ratio", value: fmt(o.payoff_ratio) },
        { label: "Avg hold", value: fmt(o.avg_holding_days, 1, " d") },
        { label: "Max drawdown", value: fmt(eq?.max_drawdown_pct, 2, "%") },
        {
          label: `Curve @ ${eq?.risk_per_trade_pct ?? 1}% risk`,
          value: fmt(eq?.total_return_pct, 2, "%"),
        },
      ]
    : [];

  return (
    <div className="min-h-screen bg-[var(--bg)] text-[var(--text)]">
      <header className="border-b border-[var(--border)] bg-[var(--bg-card)] px-4 py-4 md:px-8">
        <div className="max-w-6xl mx-auto flex flex-wrap items-center gap-4 justify-between">
          <div>
            <Link
              href="/research"
              className="text-sm text-[var(--text-dim)] hover:text-[var(--text)] inline-flex items-center gap-1 mb-2"
            >
              <ArrowLeft size={14} /> Research Lab
            </Link>
            <h1 className="text-xl font-semibold">Trade simulation — P&amp;L &amp; expectancy</h1>
            <p className="text-sm text-[var(--text-dim)] mt-1">
              Phoenix signals replayed with stop / target / time exits, slippage and commissions. Read-only; no
              orders are placed.
            </p>
          </div>
          <div className="flex gap-2 items-center">
            {(available.length > 1 || file) && (
              <select
                value={file}
                onChange={(e) => selectFile(e.target.value)}
                className="text-sm bg-[var(--bg-card)] border border-[var(--border)] rounded-lg px-2 py-1.5 max-w-xs"
              >
                <option value="">Latest report</option>
                {available.map((f) => (
                  <option key={f} value={f}>
                    {f}
                  </option>
                ))}
              </select>
            )}
            <button
              type="button"
              onClick={refresh}
              className="inline-flex items-center gap-2 px-3 py-2 text-sm rounded-lg border border-[var(--border)] hover:bg-white/5"
            >
              <RefreshCw size={14} /> Refresh
            </button>
          </div>
        </div>
      </header>

      <main className="max-w-6xl mx-auto p-4 md:p-8 space-y-6">
        {loading && <p className="text-[var(--text-dim)]">Loading…</p>}

        {err && (
          <div className="rounded-lg border border-amber-500/30 bg-amber-500/10 p-4 text-sm">
            <p className="font-medium text-amber-200">No trade simulation report yet</p>
            <p className="mt-2 text-[var(--text-dim)]">{err}</p>
            <pre className="mt-3 text-xs bg-black/30 p-3 rounded overflow-x-auto">
              ./bin/mts pnl --from 2026-05-01 --to 2026-06-30 --signals BUY
            </pre>
          </div>
        )}

        {doc && v && (
          <div
            className={`rounded-lg border p-4 text-sm flex gap-3 ${
              VERDICT_STYLE[v.label] ?? "border-[var(--border)] bg-[var(--bg-card)]"
            }`}
          >
            <ShieldAlert size={18} className="shrink-0 mt-0.5" />
            <div>
              <div className="font-semibold uppercase tracking-wide text-xs">Verdict: {v.label}</div>
              {v.reasons.length > 0 && (
                <ul className="mt-1 list-disc list-inside space-y-0.5 opacity-90">
                  {v.reasons.map((r) => (
                    <li key={r}>{r}</li>
                  ))}
                </ul>
              )}
              {v.reasons.length === 0 && (
                <p className="mt-1 opacity-90">
                  Passes sample-size, expectancy and profit-factor thresholds at these assumptions.
                </p>
              )}
              {v.note && <p className="mt-1 text-xs opacity-70">{v.note}</p>}
            </div>
          </div>
        )}

        {cards.length > 0 && (
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
            {cards.map((c) => (
              <div key={c.label} className="rounded-lg border border-[var(--border)] bg-[var(--bg-card)] p-4">
                <div className="text-xs text-[var(--text-dim)] uppercase tracking-wide">{c.label}</div>
                <div className="text-2xl font-semibold mt-1">{c.value}</div>
                {"sub" in c && c.sub && <div className="text-xs text-[var(--text-dim)] mt-0.5">{c.sub}</div>}
              </div>
            ))}
          </div>
        )}

        {doc?.meta && (
          <p className="text-sm text-[var(--text-dim)]">
            Signals {doc.meta.date_from} → {doc.meta.date_to} · filter {doc.meta.signals_filter?.join(", ")} ·{" "}
            {doc.meta.sources_scanned ?? 0} sources · {doc.meta.skipped_immature ?? 0} immature skipped ·{" "}
            {doc.trades_unfilled ?? 0} unfilled
            {doc.meta.generated_at && <> · generated {new Date(doc.meta.generated_at).toLocaleString()}</>}
            {doc.reportPath && (
              <>
                {" "}
                · <code className="text-emerald-400/90">{doc.reportPath}</code>
              </>
            )}
          </p>
        )}

        {doc?.assumptions && (
          <div className="flex flex-wrap gap-2 text-xs">
            {Object.entries(doc.assumptions).map(([k, val]) => (
              <span
                key={k}
                className="rounded-full border border-[var(--border)] bg-[var(--bg-card)] px-2.5 py-1 font-mono"
              >
                {k}={String(val)}
              </span>
            ))}
          </div>
        )}

        {chart.length > 0 && (
          <div className="rounded-lg border border-[var(--border)] bg-[var(--bg-card)] p-4">
            <h3 className="text-sm font-medium mb-3">
              Equity curve (fixed-fractional, {eq?.risk_per_trade_pct ?? 1}% of equity risked per trade)
            </h3>
            <ResponsiveContainer width="100%" height={260}>
              <AreaChart data={chart}>
                <defs>
                  <linearGradient id="eqFill" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="#34d399" stopOpacity={0.35} />
                    <stop offset="100%" stopColor="#34d399" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e1e2e" />
                <XAxis dataKey="date" tick={{ fontSize: 10 }} minTickGap={24} />
                <YAxis domain={["auto", "auto"]} tick={{ fontSize: 11 }} width={48} />
                <Tooltip
                  contentStyle={{
                    background: "#1a1a24",
                    border: "1px solid #2a2a3a",
                    borderRadius: 8,
                    fontSize: 12,
                  }}
                  formatter={(value, name) => [
                    typeof value === "number" ? value.toFixed(2) : String(value),
                    name === "equity" ? "Equity" : "Drawdown %",
                  ]}
                  labelFormatter={(label, payload) => {
                    const t = payload?.[0]?.payload?.ticker;
                    return t ? `${label} · ${t}` : String(label);
                  }}
                />
                <Area type="monotone" dataKey="equity" stroke="#34d399" fill="url(#eqFill)" strokeWidth={2} />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        )}

        {o && (
          <div className="grid grid-cols-2 md:grid-cols-6 gap-3 text-sm">
            {[
              ["Wins / losses", `${o.wins} / ${o.losses}`],
              ["Avg win", fmt(o.avg_win_pct, 2, "%")],
              ["Avg loss", fmt(o.avg_loss_pct, 2, "%")],
              ["Median return", fmt(o.median_return_pct, 2, "%")],
              ["Avg MAE / MFE", `${fmt(o.avg_mae_pct, 1)} / ${fmt(o.avg_mfe_pct, 1)}%`],
              ["Max streak W / L", `${o.max_consecutive_wins} / ${o.max_consecutive_losses}`],
            ].map(([k, val]) => (
              <div key={k} className="rounded-lg border border-[var(--border)] bg-[var(--bg-card)] p-3">
                <div className="text-[10px] text-[var(--text-dim)] uppercase tracking-wide">{k}</div>
                <div className="font-semibold mt-0.5">{val}</div>
              </div>
            ))}
          </div>
        )}

        {doc && (
          <div className="grid md:grid-cols-2 gap-4">
            <BreakdownTable title="By exit reason" data={doc.by_exit_reason} />
            <BreakdownTable title="By Phoenix score" data={doc.by_phoenix_score} />
            <BreakdownTable title="By chase risk" data={doc.by_chase_risk} />
            <BreakdownTable title="By stop source" data={doc.by_stop_source} />
            <BreakdownTable title="By sector" data={doc.by_sector} />
            <BreakdownTable title="By signal date" data={doc.by_signal_date} />
          </div>
        )}

        {doc?.unfilled_reasons && Object.keys(doc.unfilled_reasons).length > 0 && (
          <div className="rounded-lg border border-[var(--border)] bg-[var(--bg-card)] p-4 text-sm">
            <div className="font-medium mb-2">Unfilled signals</div>
            <ul className="text-xs text-[var(--text-dim)] space-y-0.5">
              {Object.entries(doc.unfilled_reasons).map(([k, n]) => (
                <li key={k}>
                  <span className="font-mono text-[var(--text)]">{n}</span> · {k}
                </li>
              ))}
            </ul>
          </div>
        )}

        {doc?.meta?.no_lookahead_statement && (
          <p className="text-xs text-[var(--text-dim)]">{doc.meta.no_lookahead_statement}</p>
        )}
      </main>
    </div>
  );
}
