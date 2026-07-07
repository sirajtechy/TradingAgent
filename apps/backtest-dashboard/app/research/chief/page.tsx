"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import {
  AlertTriangle,
  ChevronRight,
  Loader2,
  RefreshCw,
  Shield,
  Target,
  TrendingUp,
} from "lucide-react";

type ChiefPick = {
  ticker: string;
  sector?: string;
  phoenix_signal?: string;
  phoenix_score?: number;
  chief_verdict?: string | null;
  chief_action?: string;
  orchestrator_score?: number | null;
  pattern_name?: string;
  stage_label?: string;
  chase_risk?: string;
  daily_change_5d_pct?: number;
  daily_change_10d_pct?: number;
  weekly_change_4w_pct?: number;
  pct_above_sma20?: number;
  technical_signal?: string;
  fundamental_score?: number;
  fundamental_band?: string;
  insider_signal?: string;
  conflict_detected?: boolean;
  gate_reason?: string | null;
  entry_price?: number;
  stop_price?: number;
  target_1?: number;
  analyze_json_path?: string;
  breakdown_path?: string;
};

type ChiefResponse = {
  ok?: boolean;
  error?: string;
  signal_date?: string;
  markdown?: string | null;
  executive_summary?: {
    phoenix_buy_count?: number;
    strong_buy_count?: number;
    avoid_count?: number;
    hold_count?: number;
    top_pick?: string;
    headline?: string;
  };
  session_backdrop?: Record<string, { signal?: string; score?: number; summary?: string }>;
  picks?: ChiefPick[];
  paths?: Record<string, string | null>;
};

function verdictStyle(v: string | null | undefined) {
  const x = (v || "").toLowerCase();
  if (x.includes("strong buy") || x === "buy" || x === "bullish")
    return "bg-emerald-500/15 text-emerald-300 border-emerald-500/30";
  if (x === "avoid") return "bg-red-500/15 text-red-300 border-red-500/30";
  if (x === "hold" || x === "neutral") return "bg-amber-500/15 text-amber-300 border-amber-500/30";
  return "bg-zinc-500/15 text-zinc-300 border-zinc-500/30";
}

function chaseStyle(r: string | null | undefined) {
  const x = (r || "").toLowerCase();
  if (x === "elevated" || x === "high" || x === "severe") return "text-red-400";
  if (x === "moderate") return "text-amber-400";
  return "text-emerald-400";
}

function fmtPct(n?: number) {
  if (n == null || Number.isNaN(n)) return "—";
  const sign = n > 0 ? "+" : "";
  return `${sign}${n.toFixed(1)}%`;
}

export default function ChiefOfStaffPage() {
  const [date, setDate] = useState("");
  const [loading, setLoading] = useState(true);
  const [data, setData] = useState<ChiefResponse | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [expanded, setExpanded] = useState<string | null>(null);

  const load = useCallback(() => {
    setLoading(true);
    setErr(null);
    const params = new URLSearchParams();
    if (date) params.set("date", date);
    fetch(`/api/research/chief?${params}`)
      .then(async (r) => {
        const d = (await r.json()) as ChiefResponse;
        if (!r.ok || !d.ok) throw new Error(d.error ?? "Failed to load chief summary");
        setData(d);
        if (!date && d.signal_date) setDate(d.signal_date);
      })
      .catch((e) => setErr(e instanceof Error ? e.message : "Load failed"))
      .finally(() => setLoading(false));
  }, [date]);

  useEffect(() => {
    load();
  }, [load]);

  const ex = data?.executive_summary;

  return (
    <div className="p-6 max-w-5xl mx-auto space-y-6">
      <header className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <div className="flex items-center gap-2 text-amber-400 text-xs font-medium uppercase tracking-wider mb-1">
            <Shield size={14} />
            Chief of Staff
          </div>
          <h1 className="text-2xl font-bold">Daily Executive Brief</h1>
          <p className="text-sm text-[var(--text-dim)] mt-1 max-w-xl">
            Full agent counseling — Phoenix scan vs Technical + Fundamental + Context desks.
            Mobile: ask OpenClaw &quot;chief brief&quot; or &quot;load chief summary&quot;.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <input
            type="date"
            value={date}
            onChange={(e) => setDate(e.target.value)}
            className="bg-[var(--bg-card)] border border-[var(--border)] rounded-lg px-3 py-2 text-sm"
          />
          <button
            type="button"
            onClick={load}
            className="flex items-center gap-2 px-3 py-2 rounded-lg bg-emerald-600/20 text-emerald-300 border border-emerald-500/30 text-sm hover:bg-emerald-600/30"
          >
            <RefreshCw size={14} className={loading ? "animate-spin" : ""} />
            Refresh
          </button>
        </div>
      </header>

      {loading && (
        <div className="flex items-center gap-2 text-[var(--text-dim)] py-12 justify-center">
          <Loader2 className="animate-spin" size={20} />
          Loading chief summary…
        </div>
      )}

      {!loading && err && (
        <div className="rounded-xl border border-red-500/30 bg-red-500/10 p-4 text-sm text-red-200">
          {err}
          <div className="mt-2 text-xs text-red-300/80 font-mono">
            python3 scripts/buy_brief_mobile.py chief --date YYYY-MM-DD
          </div>
        </div>
      )}

      {!loading && data?.ok && (
        <>
          <section className="grid grid-cols-2 md:grid-cols-4 gap-3">
            {[
              { label: "Phoenix BUY", value: ex?.phoenix_buy_count ?? 0, color: "text-indigo-300" },
              { label: "Actionable", value: ex?.strong_buy_count ?? 0, color: "text-emerald-300" },
              { label: "Avoid", value: ex?.avoid_count ?? 0, color: "text-red-300" },
              { label: "Hold", value: ex?.hold_count ?? 0, color: "text-amber-300" },
            ].map((c) => (
              <div
                key={c.label}
                className="rounded-xl border border-[var(--border)] bg-[var(--bg-card)] p-4"
              >
                <div className="text-[10px] uppercase text-[var(--text-dim)]">{c.label}</div>
                <div className={`text-2xl font-bold ${c.color}`}>{c.value}</div>
              </div>
            ))}
          </section>

          <section className="rounded-xl border border-amber-500/25 bg-amber-500/5 p-4">
            <div className="text-xs text-amber-400/80 uppercase mb-1">Signal date {data.signal_date}</div>
            <p className="text-sm">{ex?.headline}</p>
            {ex?.top_pick && (
              <p className="text-sm mt-2 text-emerald-300">
                Top pick: <strong>{ex.top_pick}</strong>
              </p>
            )}
          </section>

          {data.session_backdrop && Object.keys(data.session_backdrop).length > 0 && (
            <section className="rounded-xl border border-[var(--border)] bg-[var(--bg-card)] p-4">
              <h2 className="text-sm font-semibold mb-3">Session backdrop</h2>
              <div className="grid md:grid-cols-3 gap-3 text-xs">
                {Object.entries(data.session_backdrop).map(([k, v]) => (
                  <div key={k} className="rounded-lg bg-[var(--bg)] p-3 border border-[var(--border)]">
                    <div className="font-medium capitalize text-emerald-400/90">{k.replace("_", " ")}</div>
                    <div className="text-[var(--text-dim)] mt-1">{v.summary || `${v.signal} (${v.score})`}</div>
                  </div>
                ))}
              </div>
            </section>
          )}

          <section className="space-y-3">
            <h2 className="text-sm font-semibold flex items-center gap-2">
              <Target size={16} className="text-emerald-400" />
              BUY picks — full desk review
            </h2>
            {(data.picks ?? []).map((pick) => {
              const open = expanded === pick.ticker;
              return (
                <article
                  key={pick.ticker}
                  className="rounded-xl border border-[var(--border)] bg-[var(--bg-card)] overflow-hidden"
                >
                  <button
                    type="button"
                    onClick={() => setExpanded(open ? null : pick.ticker)}
                    className="w-full text-left p-4 flex flex-wrap items-center gap-3 hover:bg-[var(--bg)]/50 transition-colors"
                  >
                    <div className="font-bold text-lg">{pick.ticker}</div>
                    <span className="text-xs text-[var(--text-dim)]">{pick.sector}</span>
                    <span
                      className={`text-xs px-2 py-0.5 rounded-full border ${verdictStyle(pick.chief_verdict)}`}
                    >
                      {pick.chief_verdict || "pending"}
                    </span>
                    <span className="text-xs text-[var(--text-dim)]">
                      Phoenix {pick.phoenix_score?.toFixed(1)}
                    </span>
                    {pick.orchestrator_score != null && (
                      <span className="text-xs text-emerald-400/80">
                        Fusion {pick.orchestrator_score.toFixed(1)}
                      </span>
                    )}
                    <ChevronRight
                      size={16}
                      className={`ml-auto text-[var(--text-dim)] transition-transform ${open ? "rotate-90" : ""}`}
                    />
                  </button>

                  <div className="px-4 pb-4 space-y-3">
                    <p className="text-sm text-amber-200/90 flex items-start gap-2">
                      <TrendingUp size={14} className="shrink-0 mt-0.5" />
                      {pick.chief_action}
                    </p>

                    {open && (
                      <div className="grid md:grid-cols-2 gap-3 text-xs border-t border-[var(--border)] pt-3">
                        <div className="space-y-1">
                          <div className="font-medium text-[var(--text-dim)] uppercase">Technical</div>
                          <div>Pattern: {pick.pattern_name || "—"}</div>
                          <div>Stage: {pick.stage_label || "—"}</div>
                          <div>
                            Strategies:{" "}
                            <span className={pick.technical_signal === "bearish" ? "text-red-400" : ""}>
                              {pick.technical_signal || "—"}
                            </span>
                          </div>
                          <div>
                            Extension:{" "}
                            <span className={chaseStyle(pick.chase_risk)}>{pick.chase_risk || "—"}</span>
                          </div>
                          <div>5d {fmtPct(pick.daily_change_5d_pct)} · 10d {fmtPct(pick.daily_change_10d_pct)}</div>
                          <div>4w {fmtPct(pick.weekly_change_4w_pct)} · +SMA20 {fmtPct(pick.pct_above_sma20)}</div>
                        </div>
                        <div className="space-y-1">
                          <div className="font-medium text-[var(--text-dim)] uppercase">Fundamental & context</div>
                          <div>
                            FA: {pick.fundamental_score ?? "—"} ({pick.fundamental_band || "—"})
                          </div>
                          <div>Insider: {pick.insider_signal || "—"}</div>
                          {pick.gate_reason && (
                            <div className="text-red-400 flex gap-1 items-start">
                              <AlertTriangle size={12} className="shrink-0 mt-0.5" />
                              {pick.gate_reason}
                            </div>
                          )}
                          {(pick.entry_price || pick.stop_price || pick.target_1) && (
                            <div className="font-mono text-[10px] mt-2 text-[var(--text-dim)]">
                              Entry {pick.entry_price?.toFixed(2)} · Stop {pick.stop_price?.toFixed(2)} · T1{" "}
                              {pick.target_1?.toFixed(2)}
                            </div>
                          )}
                        </div>
                        <div className="md:col-span-2 flex flex-wrap gap-2 pt-1">
                          {pick.breakdown_path && (
                            <Link
                              href={`/research/analyze?date=${data.signal_date}&ticker=${pick.ticker}`}
                              className="text-emerald-400 hover:underline text-xs"
                            >
                              Deep analyze →
                            </Link>
                          )}
                        </div>
                      </div>
                    )}
                  </div>
                </article>
              );
            })}
          </section>

          {data.markdown && (
            <details className="rounded-xl border border-[var(--border)] bg-[var(--bg-card)]">
              <summary className="p-4 cursor-pointer text-sm font-medium">Full markdown brief (mobile export)</summary>
              <pre className="p-4 text-xs overflow-x-auto whitespace-pre-wrap text-[var(--text-dim)] border-t border-[var(--border)] max-h-96 overflow-y-auto">
                {data.markdown}
              </pre>
            </details>
          )}
        </>
      )}
    </div>
  );
}
