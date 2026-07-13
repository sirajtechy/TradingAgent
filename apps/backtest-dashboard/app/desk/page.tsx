"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import {
  Activity,
  AlertTriangle,
  ArrowRight,
  Loader2,
  RefreshCw,
  Target,
  TrendingUp,
} from "lucide-react";
import { fmtMoney, SignalPill } from "../research/analyze/analyzeUi";
import { WorkflowRunnerPanel } from "../components/WorkflowRunnerPanel";
import { DeskScreensPhase235 } from "./DeskScreensPhase235";

type Regime = {
  available?: boolean;
  state?: string;
  light?: string;
  exposure_pct?: number;
  index?: string;
  close?: number;
  sma_40w?: number;
  pct_vs_sma_40w?: number;
  supertrend_bull?: boolean;
  above_40w_sma?: boolean;
};

type Market = {
  context_available?: boolean;
  context_date?: string;
  context_stale?: boolean;
  context_age_days?: number | null;
  vix?: number;
  vix_regime?: string;
  spy_change_5d_pct?: number;
  spy_change_20d_pct?: number;
  sector_leaders?: (string | { label?: string; ticker?: string })[];
  sector_laggards?: (string | { label?: string; ticker?: string })[];
  market_signal?: string;
};

type TierStat = {
  tp?: number;
  fp?: number;
  tn?: number;
  fn?: number;
  n?: number;
  precision_pct?: number | null;
  recall_pct?: number | null;
  f1_pct?: number | null;
  specificity_pct?: number | null;
};

type Candidate = {
  ticker: string;
  sector?: string;
  phoenix_signal?: string;
  phoenix_score?: number;
  pattern_name?: string | null;
  technical_signal?: string;
  fusion_final_signal?: string | null;
  entry_price?: number | null;
  stop_price?: number | null;
  target_price?: number | null;
  chase_risk?: string | null;
  extension_summary?: string | null;
};

type Freshness = {
  stale?: boolean;
  age_hours?: number | null;
  refresh_attempted?: boolean;
  refresh_error?: string | null;
};

type DeskResponse = {
  ok?: boolean;
  error?: string;
  signal_date?: string;
  master_path?: string | null;
  freshness?: Freshness;
  health?: {
    as_of?: string;
    regime?: Regime;
    market?: Market;
    track_record?: {
      runs?: number;
      tiers?: Record<string, TierStat>;
      base_rate?: TierStat;
    };
  };
  candidates?: {
    ok?: boolean;
    error?: string;
    counts?: { buy?: number; watch?: number; total?: number };
    track_record?: Record<string, TierStat>;
    candidates?: Candidate[];
  };
};

function regimeLabel(state?: string) {
  if (state === "confirmed_uptrend") return "Confirmed Uptrend";
  if (state === "under_pressure") return "Under Pressure";
  if (state === "correction") return "Correction";
  return state || "Unknown";
}

function regimeLightClass(light?: string) {
  if (light === "green") return "bg-emerald-500 shadow-emerald-500/50";
  if (light === "yellow") return "bg-amber-400 shadow-amber-400/50";
  if (light === "red") return "bg-red-500 shadow-red-500/50";
  return "bg-zinc-500";
}

function exposureHint(pct?: number) {
  if (pct === 100) return "Full exposure — deploy capital per plan";
  if (pct === 50) return "Half exposure — be selective, tighten stops";
  if (pct === 0) return "Cash / defensive — no new buys";
  return "";
}

function chaseClass(r?: string | null) {
  const x = (r || "").toLowerCase();
  if (x === "elevated" || x === "high" || x === "severe") return "text-red-400";
  if (x === "moderate") return "text-amber-400";
  return "text-emerald-400";
}

export default function TradingDeskPage() {
  const [doc, setDoc] = useState<DeskResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [err, setErr] = useState<string | null>(null);
  const [refreshing, setRefreshing] = useState(false);
  const [planTicker, setPlanTicker] = useState("");

  const load = useCallback(
    (refresh = false) => {
      if (refresh) setRefreshing(true);
      else setLoading(true);
      setErr(null);
      const q = refresh ? "?refresh=1" : "";
      fetch(`/api/desk${q}`)
        .then(async (r) => {
          const d = (await r.json()) as DeskResponse;
          if (!d.ok) throw new Error(d.error || "Failed to load desk");
          setDoc(d);
        })
        .catch((e) => {
          setDoc(null);
          setErr(e instanceof Error ? e.message : "Failed to load");
        })
        .finally(() => {
          setLoading(false);
          setRefreshing(false);
        });
    },
    [],
  );

  useEffect(() => {
    load();
  }, [load]);

  const regime = doc?.health?.regime;
  const market = doc?.health?.market;
  const track = doc?.health?.track_record;
  const counts = doc?.candidates?.counts;
  const rows = doc?.candidates?.candidates ?? [];
  const buyTier = track?.tiers?.phoenix_buy;
  const freshness = doc?.freshness;

  return (
    <div className="max-w-6xl mx-auto p-6 space-y-8">
      <header className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Trading Desk</h1>
          <p className="text-sm text-[var(--text-dim)] mt-1">
            Signal date{" "}
            <span className="text-[var(--text)] font-medium">{doc?.signal_date ?? "—"}</span>
            {doc?.master_path && (
              <span className="ml-2 text-xs opacity-70">· {doc.master_path}</span>
            )}
          </p>
        </div>
        <div className="flex gap-2">
          <button
            type="button"
            onClick={() => load(true)}
            disabled={refreshing}
            className="inline-flex items-center gap-2 px-3 py-2 rounded-lg border border-[var(--border)] text-sm hover:bg-[var(--bg-card)] disabled:opacity-50"
          >
            {refreshing ? <Loader2 className="w-4 h-4 animate-spin" /> : <RefreshCw className="w-4 h-4" />}
            Refresh
          </button>
          <Link
            href="/research/chief"
            className="inline-flex items-center gap-2 px-3 py-2 rounded-lg bg-emerald-600/20 border border-emerald-500/30 text-emerald-300 text-sm hover:bg-emerald-600/30"
          >
            Chief brief <ArrowRight className="w-4 h-4" />
          </Link>
        </div>
      </header>

      <WorkflowRunnerPanel
        workflowId="daily_ops_full"
        title="Daily backtest & desk refresh"
        description="Same as bash scripts/autonomous_daily.sh plus desk build — spec validate, unified backtest, registry sync, buy brief, Chief summary, then refresh this page."
        defaultDate={doc?.signal_date}
        onSuccess={() => load(true)}
      />

      {loading && (
        <div className="flex items-center gap-2 text-[var(--text-dim)]">
          <Loader2 className="w-5 h-5 animate-spin" /> Loading desk…
        </div>
      )}
      {err && (
        <div className="rounded-xl border border-red-500/30 bg-red-500/10 p-4 text-red-300 text-sm flex gap-2">
          <AlertTriangle className="w-5 h-5 shrink-0" />
          {err}
        </div>
      )}

      {!loading && !err && freshness?.stale && (
        <div className="rounded-xl border border-amber-500/30 bg-amber-500/10 p-4 text-amber-200 text-sm flex items-start gap-2">
          <AlertTriangle className="w-5 h-5 shrink-0 mt-0.5" />
          <div>
            <span className="font-medium">
              Data is stale
              {freshness.age_hours != null ? ` — last generated ${freshness.age_hours}h ago.` : "."}
            </span>{" "}
            {freshness.refresh_attempted && freshness.refresh_error
              ? `Auto-refresh failed (${freshness.refresh_error}). What you're seeing may not reflect today's market — including today's sector rotation.`
              : freshness.refresh_attempted
                ? "An auto-refresh just ran — reload if this banner persists."
                : "Click Refresh to regenerate against today's data."}
          </div>
        </div>
      )}

      {!loading && doc && (
        <>
          {/* Screen 1 — Market Health */}
          <section>
            <h2 className="text-xs uppercase tracking-widest text-[var(--text-dim)] mb-3 flex items-center gap-2">
              <Activity className="w-4 h-4" /> Screen 1 — Market Health
            </h2>
            <div className="grid md:grid-cols-3 gap-4">
              <div className="md:col-span-1 rounded-xl border border-[var(--border)] bg-[var(--bg-card)] p-5">
                <div className="flex items-center gap-3 mb-3">
                  <div
                    className={`w-4 h-4 rounded-full shadow-lg ${regimeLightClass(regime?.light)}`}
                  />
                  <span className="text-lg font-semibold">{regimeLabel(regime?.state)}</span>
                </div>
                <div className="text-3xl font-bold tabular-nums">{regime?.exposure_pct ?? "—"}%</div>
                <div className="text-xs text-[var(--text-dim)] mt-1">Recommended exposure</div>
                <p className="text-sm text-[var(--text-dim)] mt-3">{exposureHint(regime?.exposure_pct)}</p>
              </div>

              <div className="rounded-xl border border-[var(--border)] bg-[var(--bg-card)] p-5 space-y-2 text-sm">
                <div className="text-xs uppercase tracking-wide text-[var(--text-dim)]">Regime index</div>
                <div className="font-medium">{regime?.index ?? "—"}</div>
                <div className="grid grid-cols-2 gap-2 pt-2">
                  <div>
                    <div className="text-[var(--text-dim)] text-xs">Close</div>
                    <div className="font-mono">{regime?.close != null ? fmtMoney(regime.close) : "—"}</div>
                  </div>
                  <div>
                    <div className="text-[var(--text-dim)] text-xs">40w SMA</div>
                    <div className="font-mono">{regime?.sma_40w != null ? fmtMoney(regime.sma_40w) : "—"}</div>
                  </div>
                  <div>
                    <div className="text-[var(--text-dim)] text-xs">vs 40w SMA</div>
                    <div className="font-mono">
                      {regime?.pct_vs_sma_40w != null ? `${regime.pct_vs_sma_40w > 0 ? "+" : ""}${regime.pct_vs_sma_40w}%` : "—"}
                    </div>
                  </div>
                  <div>
                    <div className="text-[var(--text-dim)] text-xs">Supertrend</div>
                    <div>{regime?.supertrend_bull ? "Bull" : "Bear"}</div>
                  </div>
                </div>
              </div>

              <div className="rounded-xl border border-[var(--border)] bg-[var(--bg-card)] p-5 space-y-2 text-sm">
                <div className="flex items-center justify-between">
                  <div className="text-xs uppercase tracking-wide text-[var(--text-dim)]">Context</div>
                  {market?.context_stale && (
                    <span
                      title={`Sector data last refreshed ${market.context_date ?? "unknown"} — run the "Refresh session context" workflow`}
                      className="text-[10px] font-medium text-amber-300 bg-amber-500/10 border border-amber-500/30 rounded px-1.5 py-0.5"
                    >
                      {market.context_age_days != null ? `${market.context_age_days}d stale` : "stale"}
                    </span>
                  )}
                </div>
                {market?.vix != null && (
                  <div className="flex justify-between">
                    <span className="text-[var(--text-dim)]">VIX</span>
                    <span>
                      {market.vix.toFixed(1)}
                      {market.vix_regime ? ` (${market.vix_regime})` : ""}
                    </span>
                  </div>
                )}
                {market?.spy_change_5d_pct != null && (
                  <div className="flex justify-between">
                    <span className="text-[var(--text-dim)]">SPY 5d</span>
                    <span>{market.spy_change_5d_pct > 0 ? "+" : ""}{market.spy_change_5d_pct}%</span>
                  </div>
                )}
                {market?.sector_leaders && market.sector_leaders.length > 0 && (
                  <div className="pt-1">
                    <div className="text-[var(--text-dim)] text-xs mb-1">Leaders</div>
                    <div className="text-xs">{market.sector_leaders.slice(0, 4).map(s => typeof s === "string" ? s : (s.label ?? s.ticker ?? "")).join(", ")}</div>
                  </div>
                )}
                {market?.sector_laggards && market.sector_laggards.length > 0 && (
                  <div className="pt-1">
                    <div className="text-[var(--text-dim)] text-xs mb-1">Laggards</div>
                    <div className="text-xs">{market.sector_laggards.slice(0, 4).map(s => typeof s === "string" ? s : (s.label ?? s.ticker ?? "")).join(", ")}</div>
                  </div>
                )}
                {market?.context_stale && (
                  <div className="pt-1 text-[11px] text-amber-300/80 leading-snug">
                    Sector data may not reflect today&apos;s rotation — refresh session context to update.
                  </div>
                )}
                {buyTier && buyTier.n != null && buyTier.n > 0 && (
                  <div className="pt-2 border-t border-[var(--border)] mt-2">
                    <div className="text-[var(--text-dim)] text-xs">Phoenix BUY precision ({track?.runs} runs)</div>
                    <div className="font-semibold text-emerald-400">{buyTier.precision_pct}%</div>
                    <div className="text-xs text-[var(--text-dim)]">{buyTier.tp}/{buyTier.n} targets hit</div>
                  </div>
                )}
              </div>
            </div>
          </section>

          {/* Screen 2 — Today's Candidates */}
          <section>
            <div className="flex items-center justify-between mb-3">
              <h2 className="text-xs uppercase tracking-widest text-[var(--text-dim)] flex items-center gap-2">
                <Target className="w-4 h-4" /> Screen 2 — Today&apos;s Candidates
              </h2>
              <div className="text-sm text-[var(--text-dim)]">
                <span className="text-emerald-400 font-medium">{counts?.buy ?? 0} BUY</span>
                {" · "}
                <span className="text-amber-400 font-medium">{counts?.watch ?? 0} WATCH</span>
              </div>
            </div>

            {doc.candidates?.error && (
              <div className="rounded-xl border border-amber-500/30 bg-amber-500/10 p-4 text-amber-200 text-sm mb-4">
                {doc.candidates.error}
              </div>
            )}

            {rows.length === 0 ? (
              <div className="rounded-xl border border-[var(--border)] bg-[var(--bg-card)] p-8 text-center text-[var(--text-dim)]">
                <TrendingUp className="w-8 h-8 mx-auto mb-2 opacity-40" />
                No BUY/WATCH candidates for this date. Use <strong>Run backtest</strong> above or{" "}
                <code className="text-xs bg-[var(--bg)] px-1 rounded">./bin/mts daily</code>.
              </div>
            ) : (
              <div className="overflow-x-auto rounded-xl border border-[var(--border)]">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="border-b border-[var(--border)] bg-[var(--bg-card)] text-left text-xs uppercase tracking-wide text-[var(--text-dim)]">
                      <th className="p-3">Ticker</th>
                      <th className="p-3">Signal</th>
                      <th className="p-3">Score</th>
                      <th className="p-3">Sector</th>
                      <th className="p-3">Entry</th>
                      <th className="p-3">Stop</th>
                      <th className="p-3">Target</th>
                      <th className="p-3">Chase</th>
                      <th className="p-3"></th>
                    </tr>
                  </thead>
                  <tbody>
                    {rows.map((r) => (
                      <tr key={r.ticker} className="border-b border-[var(--border)]/50 hover:bg-[var(--bg-card)]/50">
                        <td className="p-3 font-semibold">{r.ticker}</td>
                        <td className="p-3">
                          <SignalPill signal={r.phoenix_signal} />
                        </td>
                        <td className="p-3 font-mono">{r.phoenix_score?.toFixed(1) ?? "—"}</td>
                        <td className="p-3 text-[var(--text-dim)]">{r.sector}</td>
                        <td className="p-3 font-mono">{r.entry_price != null ? fmtMoney(r.entry_price) : "—"}</td>
                        <td className="p-3 font-mono">{r.stop_price != null ? fmtMoney(r.stop_price) : "—"}</td>
                        <td className="p-3 font-mono">{r.target_price != null ? fmtMoney(r.target_price) : "—"}</td>
                        <td className={`p-3 capitalize ${chaseClass(r.chase_risk)}`}>{r.chase_risk ?? "—"}</td>
                        <td className="p-3">
                          <button
                            type="button"
                            onClick={() => setPlanTicker(r.ticker)}
                            className="text-amber-400 hover:underline text-xs mr-2"
                          >
                            Plan
                          </button>
                          <Link
                            href={`/research/analyze?ticker=${r.ticker}&date=${doc.signal_date}`}
                            className="text-emerald-400 hover:underline text-xs"
                          >
                            Analyze
                          </Link>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}

            <p className="text-xs text-[var(--text-dim)] mt-3">
              Phoenix scan from master_pilot — not buy orders. For Chief counseling with FA + extension guardrails, see{" "}
              <Link href="/research/chief" className="text-emerald-400 hover:underline">
                Chief of Staff
              </Link>
              . Pullback-reversal detector is audition-only (not wired to signals yet).
            </p>
          </section>

          <DeskScreensPhase235
            signalDate={doc.signal_date}
            planTicker={planTicker}
            onPlanTicker={setPlanTicker}
          />
        </>
      )}
    </div>
  );
}
