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

function ConfusionGrid({ tier, label }: { tier: TierStat; label: string }) {
  const tp = tier.tp ?? 0;
  const fp = tier.fp ?? 0;
  const tn = tier.tn ?? 0;
  const fn = tier.fn ?? 0;
  const hasData = tp + fp + tn + fn > 0;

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
          <div className="rounded-lg bg-emerald-500/10 border border-emerald-500/30 p-2">
            <div className="text-lg font-bold text-emerald-400">{tp}</div>
            <div className="text-[10px] text-emerald-400/70">TP</div>
          </div>
          <div className="rounded-lg bg-orange-500/10 border border-orange-500/30 p-2">
            <div className="text-lg font-bold text-orange-300">{fp}</div>
            <div className="text-[10px] text-orange-300/70">FP</div>
          </div>
          <div className="rounded-lg bg-red-500/10 border border-red-500/30 p-2">
            <div className="text-lg font-bold text-red-400">{fn}</div>
            <div className="text-[10px] text-red-400/70">FN</div>
          </div>
          <div className="rounded-lg bg-[var(--bg)] border border-[var(--border)] p-2">
            <div className="text-lg font-bold text-[var(--text-dim)]">{tn}</div>
            <div className="text-[10px]">TN</div>
          </div>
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
                <ConfusionGrid key={key} tier={tier} label={TIER_LABELS[key] ?? key} />
              ))}
            </div>
          )}
          {!loading && doc && runs === 0 && (
            <p className="text-sm text-[var(--text-dim)]">
              No post-refactor lake runs yet. Run the campaign above.
            </p>
          )}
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
