"use client";

import { Suspense, useCallback, useEffect, useState } from "react";
import { AlertTriangle, ChevronDown, ChevronUp, Loader2, TrendingUp } from "lucide-react";
import { WorkflowRunnerPanel } from "../components/WorkflowRunnerPanel";
import TechnicalBacktestLab from "../research/backtests/TechnicalBacktestLab";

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

type LakeDoc = {
  ok?: boolean;
  error?: string;
  generated_at?: string;
  date_range?: { first?: string | null; last?: string | null };
  pre_refactor_baseline_available?: boolean;
  pre_refactor_baseline_note?: string | null;
  runs?: number;
  run_dates?: string[];
  runs_skipped_immature?: number;
  base_rate?: TierStat;
  tiers?: Record<string, TierStat>;
};

const TIER_LABELS: Record<string, string> = {
  phoenix_buy: "Phoenix BUY",
  phoenix_buy_watch: "Phoenix BUY + WATCH",
  technical_bullish: "Technical bullish",
};

function pct(v?: number | null): string {
  return v == null ? "—" : `${v.toFixed(1)}%`;
}

type TierKey = "phoenix_buy" | "phoenix_buy_watch" | "technical_bullish";
type ClassKey = "tp" | "fp" | "fn" | "tn";

const CELL_STYLES: Record<ClassKey, string> = {
  tp: "bg-emerald-500/10 border-emerald-500/30 text-emerald-400 hover:bg-emerald-500/20",
  fp: "bg-orange-500/10 border-orange-500/30 text-orange-300 hover:bg-orange-500/20",
  fn: "bg-red-500/10 border-red-500/30 text-red-400 hover:bg-red-500/20",
  tn: "bg-[var(--bg)] border-[var(--border)] text-[var(--text-dim)] hover:bg-white/[0.04]",
};

function ConfusionGrid({
  tier,
  tierKey,
  label,
  onCellClick,
  activeCell,
}: {
  tier: TierStat;
  tierKey: TierKey;
  label: string;
  onCellClick: (tier: TierKey, cls: ClassKey) => void;
  activeCell: { tier: TierKey; cls: ClassKey } | null;
}) {
  const tp = tier.tp ?? 0;
  const fp = tier.fp ?? 0;
  const tn = tier.tn ?? 0;
  const fn = tier.fn ?? 0;
  const hasData = tp + fp + tn + fn > 0;
  const cells: Array<{ key: ClassKey; value: number }> = [
    { key: "tp", value: tp },
    { key: "fp", value: fp },
    { key: "fn", value: fn },
    { key: "tn", value: tn },
  ];

  return (
    <div className="rounded-xl border border-[var(--border)] bg-[var(--bg-card)] p-4">
      <div className="flex items-center justify-between mb-3">
        <h3 className="font-semibold text-sm">{label}</h3>
        {hasData && <span className="text-xs text-[var(--text-dim)]">n={tp + fp + tn + fn}</span>}
      </div>
      {!hasData ? (
        <p className="text-sm text-[var(--text-dim)]">No resolved signals yet.</p>
      ) : (
        <div className="grid grid-cols-4 gap-2 text-center text-xs">
          {cells.map(({ key, value }) => {
            const active = activeCell?.tier === tierKey && activeCell?.cls === key;
            return (
              <button
                key={key}
                type="button"
                onClick={() => onCellClick(tierKey, key)}
                className={`rounded-lg border p-2 transition-colors ${CELL_STYLES[key]} ${
                  active ? "ring-2 ring-white/40" : ""
                }`}
              >
                <div className="text-lg font-bold">{value}</div>
                <div className="text-[10px] uppercase">{key}</div>
              </button>
            );
          })}
        </div>
      )}
      {hasData && (
        <p className="text-[10px] text-[var(--text-dim)] mt-2">Click a cell to list its tickers</p>
      )}
    </div>
  );
}

type TickerRow = {
  signal_date: string;
  ticker: string;
  sector?: string | null;
  classification: ClassKey;
  phoenix_signal?: string | null;
  phoenix_score?: number | null;
  technical_signal?: string | null;
  pattern_name?: string | null;
  target_hit: boolean;
  entry_price?: number | null;
  exit_price?: number | null;
  target_price?: number | null;
  stop_price?: number | null;
};

type TickerBreakdownDoc = {
  ok?: boolean;
  error?: string;
  total_rows?: number;
  truncated?: boolean;
  dates_scanned?: number;
  rows?: TickerRow[];
};

function TickerDrilldown({ tier, cls }: { tier: TierKey; cls: ClassKey }) {
  const [doc, setDoc] = useState<TickerBreakdownDoc | null>(null);
  const [loading, setLoading] = useState(true);
  const [err, setErr] = useState<string | null>(null);

  useEffect(() => {
    setLoading(true);
    setErr(null);
    fetch(`/api/desk/backtest-lake/tickers?tier=${tier}&classification=${cls}&limit=200`)
      .then(async (r) => {
        const d = (await r.json()) as TickerBreakdownDoc;
        if (!d.ok) throw new Error(d.error || "Failed to load tickers");
        setDoc(d);
      })
      .catch((e) => setErr(e instanceof Error ? e.message : "Failed to load"))
      .finally(() => setLoading(false));
  }, [tier, cls]);

  return (
    <div className="rounded-xl border border-[var(--border)] bg-[var(--bg-card)] p-4">
      <div className="flex items-center justify-between mb-3">
        <h3 className="font-semibold text-sm">
          {TIER_LABELS[tier] ?? tier} — <span className="uppercase">{cls}</span> tickers
        </h3>
        {doc && (
          <span className="text-xs text-[var(--text-dim)]">
            {doc.total_rows} total{doc.truncated ? " (showing first 200)" : ""} · {doc.dates_scanned} dates
          </span>
        )}
      </div>
      {loading && (
        <div className="flex items-center gap-2 text-[var(--text-dim)] text-sm">
          <Loader2 className="w-4 h-4 animate-spin" /> Loading…
        </div>
      )}
      {err && (
        <div className="rounded-lg border border-red-500/30 bg-red-500/10 p-3 text-red-300 text-sm">{err}</div>
      )}
      {!loading && doc && (doc.rows?.length ?? 0) === 0 && (
        <p className="text-sm text-[var(--text-dim)]">No tickers in this bucket.</p>
      )}
      {!loading && doc && (doc.rows?.length ?? 0) > 0 && (
        <div className="overflow-x-auto max-h-96 overflow-y-auto">
          <table className="w-full text-xs">
            <thead className="sticky top-0 bg-[var(--bg-card)]">
              <tr className="border-b border-[var(--border)] text-left text-[var(--text-dim)]">
                <th className="p-2">Date</th>
                <th className="p-2">Ticker</th>
                <th className="p-2">Sector</th>
                <th className="p-2">Phoenix</th>
                <th className="p-2">Score</th>
                <th className="p-2">Pattern</th>
                <th className="p-2">Target hit</th>
                <th className="p-2">Entry</th>
                <th className="p-2">Exit</th>
              </tr>
            </thead>
            <tbody>
              {doc.rows!.map((r, i) => (
                <tr key={`${r.signal_date}-${r.ticker}-${i}`} className="border-b border-[var(--border)]/50">
                  <td className="p-2 text-[var(--text-dim)]">{r.signal_date}</td>
                  <td className="p-2 font-semibold">{r.ticker}</td>
                  <td className="p-2 text-[var(--text-dim)]">{r.sector ?? "—"}</td>
                  <td className="p-2">{r.phoenix_signal ?? "—"}</td>
                  <td className="p-2 font-mono">{r.phoenix_score?.toFixed(1) ?? "—"}</td>
                  <td className="p-2 text-[var(--text-dim)]">{r.pattern_name ?? "—"}</td>
                  <td className={r.target_hit ? "p-2 text-emerald-400" : "p-2 text-red-400"}>
                    {r.target_hit ? "Yes" : "No"}
                  </td>
                  <td className="p-2 font-mono">{r.entry_price?.toFixed(2) ?? "—"}</td>
                  <td className="p-2 font-mono">{r.exit_price?.toFixed(2) ?? "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

function LakeCampaignSection({ onRefresh }: { onRefresh: () => void }) {
  const [doc, setDoc] = useState<LakeDoc | null>(null);
  const [loading, setLoading] = useState(true);
  const [err, setErr] = useState<string | null>(null);
  const [open, setOpen] = useState(false);

  const load = useCallback(() => {
    setLoading(true);
    setErr(null);
    fetch("/api/desk/backtest-lake")
      .then(async (r) => {
        const d = (await r.json()) as LakeDoc;
        if (!d.ok) throw new Error(d.error || "Failed to load backtest lake");
        setDoc(d);
      })
      .catch((e) => setErr(e instanceof Error ? e.message : "Failed to load"))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const runs = doc?.runs ?? 0;
  const tiers = doc?.tiers ?? {};
  const [activeCell, setActiveCell] = useState<{ tier: TierKey; cls: ClassKey } | null>(null);

  return (
    <section className="rounded-xl border border-[var(--border)] bg-[var(--bg-card)] overflow-hidden">
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        className="w-full flex items-center justify-between px-4 py-3 text-left hover:bg-white/[0.02]"
      >
        <div>
          <h2 className="text-sm font-semibold">Multi-date lake campaign (2024–2025)</h2>
          <p className="text-xs text-[var(--text-dim)] mt-0.5">
            Rigorous 48-date sweep · {runs} completed runs in lake
          </p>
        </div>
        {open ? <ChevronUp size={16} /> : <ChevronDown size={16} />}
      </button>

      {open && (
        <div className="border-t border-[var(--border)] p-4 space-y-4">
          <WorkflowRunnerPanel
            workflowId="backtest_lake_campaign"
            title="Run lake campaign"
            description="48 dates (2/month), full halal universe, technical-only. Idempotent."
            hideDate
            compact
            onSuccess={() => {
              load();
              onRefresh();
            }}
          />

          {loading && (
            <div className="flex items-center gap-2 text-[var(--text-dim)] text-sm">
              <Loader2 className="w-4 h-4 animate-spin" /> Loading lake metrics…
            </div>
          )}
          {err && (
            <div className="rounded-lg border border-red-500/30 bg-red-500/10 p-3 text-red-300 text-sm flex gap-2">
              <AlertTriangle className="w-4 h-4 shrink-0" /> {err}
            </div>
          )}
          {!loading && doc && runs > 0 && (
            <div className="grid md:grid-cols-3 gap-3">
              {Object.entries(tiers).map(([key, tier]) => (
                <ConfusionGrid
                  key={key}
                  tier={tier}
                  tierKey={key as TierKey}
                  label={TIER_LABELS[key] ?? key}
                  activeCell={activeCell}
                  onCellClick={(t, c) =>
                    setActiveCell((prev) => (prev?.tier === t && prev?.cls === c ? null : { tier: t, cls: c }))
                  }
                />
              ))}
            </div>
          )}
          {!loading && doc && runs === 0 && (
            <p className="text-sm text-[var(--text-dim)]">
              No post-refactor lake runs yet. Run the campaign above.
            </p>
          )}
          {activeCell && <TickerDrilldown tier={activeCell.tier} cls={activeCell.cls} />}
        </div>
      )}
    </section>
  );
}

export default function BacktestLabPage() {
  const [registryKey, setRegistryKey] = useState(0);

  return (
    <div className="max-w-5xl mx-auto p-6 space-y-8">
      <header>
        <h1 className="text-2xl font-bold tracking-tight">Backtest Lab</h1>
        <p className="text-sm text-[var(--text-dim)] mt-1">
          Precision-first: run backtests from UI, then inspect per-agent TP / FP / TN / FN by sector.
          No CLI required.
        </p>
      </header>

      <WorkflowRunnerPanel
        workflowId="unified"
        title="Run parallel universe backtest"
        description="11 sector jobs in parallel → master_pilot.json → registry sync. Pick signal date + profile."
        onSuccess={() => setRegistryKey((k) => k + 1)}
      />

      <section>
        <h2 className="text-xs uppercase tracking-widest text-[var(--text-dim)] mb-3 flex items-center gap-2">
          <TrendingUp className="w-4 h-4" /> Registry — per-agent confusion matrix
        </h2>
        <p className="text-xs text-[var(--text-dim)] mb-4">
          Click matrix cells to list tickers in TP / FP / TN / FN. Focus on cutting false positives while
          preserving true positives.
        </p>
        <Suspense
          fallback={
            <div className="p-6 text-sm text-[var(--text-dim)] flex items-center gap-2">
              <Loader2 className="w-4 h-4 animate-spin" /> Loading registry…
            </div>
          }
        >
          <TechnicalBacktestLab key={registryKey} />
        </Suspense>
      </section>

      <LakeCampaignSection onRefresh={() => setRegistryKey((k) => k + 1)} />
    </div>
  );
}
