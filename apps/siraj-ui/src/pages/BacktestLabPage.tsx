import { useCallback, useEffect, useMemo, useState } from "react";
import { Grid3X3, Loader2, RefreshCw, Target } from "lucide-react";
import JobPanel from "../components/JobPanel";
import ConfusionMatrixPanel from "../components/ConfusionMatrixPanel";
import { Card, InternalLink, PageHeader, SectionLabel } from "../components/ui";
import { AGENT_LABELS, BACKTEST_PROFILES, formatIngestedAt, TECHNICAL_AGENTS } from "../lib/agentLabels";
import { BUCKET_COLORS, BUCKET_LABELS, type ConfusionBucket } from "../lib/confusionBucket";
import { api, type RegistryRun, type RunDetail, type TickerDrilldownRow, todayIso } from "../services/api";
import type { MatrixMetrics } from "../types";

const BUCKETS: ConfusionBucket[] = ["TP", "FP", "TN", "FN"];

export default function BacktestLabPage() {
  const [date, setDate] = useState(todayIso());
  const [profile, setProfile] = useState("technical_recall");
  const [sectorFilter, setSectorFilter] = useState("");
  const [signalFilter, setSignalFilter] = useState("");
  const [runs, setRuns] = useState<RegistryRun[]>([]);
  const [sectors, setSectors] = useState<string[]>([]);
  const [signalDates, setSignalDates] = useState<string[]>([]);
  const [selectedRunKey, setSelectedRunKey] = useState("");
  const [detail, setDetail] = useState<RunDetail | null>(null);
  const [agents, setAgents] = useState<string[]>([]);
  const [activeAgent, setActiveAgent] = useState("phoenix");
  const [activeBucket, setActiveBucket] = useState<ConfusionBucket>("FP");
  const [drillTickers, setDrillTickers] = useState<TickerDrilldownRow[]>([]);
  const [loading, setLoading] = useState(true);
  const [syncing, setSyncing] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [minScore, setMinScore] = useState(75);
  const [includeWatch, setIncludeWatch] = useState(false);
  const [slice, setSlice] = useState<Record<string, unknown> | null>(null);
  const [labeling, setLabeling] = useState<{
    labels_ready?: boolean;
    labeled_count?: number;
    total_tickers?: number;
    label_pct?: number;
    guidance?: string;
  } | null>(null);
  const [runMode, setRunMode] = useState<"universe" | "sector">("universe");

  const loadRuns = useCallback(() => {
    setLoading(true);
    setErr(null);
    api
      .backtestRuns({ limit: 80, sector: sectorFilter || undefined, profile: profile || undefined })
      .then((d) => {
        setRuns(d.runs);
        setSectors(d.sectors.filter(Boolean));
        setSignalDates(d.signal_dates);
      })
      .catch((e) => setErr(e instanceof Error ? e.message : "Failed to load runs"))
      .finally(() => setLoading(false));
  }, [sectorFilter, profile]);

  useEffect(() => {
    loadRuns();
  }, [loadRuns]);

  useEffect(() => {
    api.latestLabeledDate().then((d) => {
      if (d.date) {
        setDate(d.date);
        setSignalFilter(d.date);
      }
    });
  }, []);

  useEffect(() => {
    api.labeling(date).then(setLabeling).catch(() => setLabeling(null));
  }, [date]);

  const filteredRuns = useMemo(() => {
    let list = runs;
    if (signalFilter) list = list.filter((r) => r.signal_date === signalFilter);
    return list;
  }, [runs, signalFilter]);

  useEffect(() => {
    if (!filteredRuns.length) {
      setSelectedRunKey("");
      return;
    }
    if (selectedRunKey && filteredRuns.some((r) => r.run_key === selectedRunKey)) return;
    setSelectedRunKey(filteredRuns[0].run_key);
  }, [filteredRuns, selectedRunKey]);

  useEffect(() => {
    if (!selectedRunKey) {
      setDetail(null);
      return;
    }
    api
      .backtestRun(selectedRunKey)
      .then((d) => {
        setDetail(d.run);
        setAgents(d.agents.length ? d.agents : [...TECHNICAL_AGENTS]);
      })
      .catch((e) => setErr(e instanceof Error ? e.message : "Run load failed"));
  }, [selectedRunKey]);

  useEffect(() => {
    if (!selectedRunKey) {
      setDrillTickers([]);
      return;
    }
    api
      .backtestDrilldown(selectedRunKey, activeAgent, activeBucket)
      .then((d) => setDrillTickers(d.tickers))
      .catch(() => setDrillTickers([]));
  }, [selectedRunKey, activeAgent, activeBucket]);

  const loadSlice = useCallback(() => {
    if (!labeling?.labels_ready) return;
    api.confusionSlice(date, minScore, includeWatch).then(setSlice).catch(() => setSlice(null));
  }, [date, minScore, includeWatch, labeling?.labels_ready]);

  useEffect(() => {
    loadSlice();
  }, [loadSlice]);

  const syncRegistry = async () => {
    setSyncing(true);
    try {
      await api.registrySync();
      loadRuns();
    } finally {
      setSyncing(false);
    }
  };

  const byAgent = detail?.confusion_matrix?.cumulative?.by_agent ?? {};
  const matrixRows = agents.filter((id) => id in byAgent).map((id) => ({ id, met: byAgent[id] || {} }));
  const activeMet = byAgent[activeAgent] || {};
  const bucketCount =
    activeBucket === "TP"
      ? activeMet.TP ?? 0
      : activeBucket === "FP"
        ? activeMet.FP ?? 0
        : activeBucket === "TN"
          ? activeMet.TN ?? 0
          : activeMet.FN ?? 0;

  const sliceMatrix = (slice?.matrix as MatrixMetrics) || null;

  const onRefresh = () => {
    loadRuns();
    loadSlice();
    if (selectedRunKey) {
      api.backtestRun(selectedRunKey).then((d) => setDetail(d.run));
    }
  };

  return (
    <>
      <PageHeader
        title="Backtest Lab"
        description="Precision-first research hub — run parallel backtests from UI, explore registry runs, per-agent confusion matrix, FP/FN drilldown."
        actions={
          <button
            type="button"
            onClick={syncRegistry}
            disabled={syncing}
            className="inline-flex items-center gap-2 px-3 py-2 rounded-lg border border-[var(--border)] text-sm hover:bg-[var(--bg-card)]"
          >
            {syncing ? <Loader2 className="w-4 h-4 animate-spin" /> : <RefreshCw className="w-4 h-4" />}
            Sync registry
          </button>
        }
      />

      {err && <p className="text-sm text-red-400 mb-4">{err}</p>}

      <div className="space-y-6">
        {/* Run controls */}
        <Card className="space-y-4">
          <div className="flex flex-wrap gap-4 items-end">
            <label className="text-sm text-[var(--text-dim)]">
              Signal date
              <input
                type="date"
                value={date}
                onChange={(e) => setDate(e.target.value)}
                className="block mt-1 bg-[var(--bg)] border border-[var(--border)] rounded-lg px-2 py-1.5 text-sm"
              />
            </label>
            <label className="text-sm text-[var(--text-dim)]">
              Profile
              <select
                value={profile}
                onChange={(e) => setProfile(e.target.value)}
                className="block mt-1 bg-[var(--bg)] border border-[var(--border)] rounded-lg px-2 py-1.5 text-sm min-w-[220px]"
              >
                {BACKTEST_PROFILES.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.label}
                  </option>
                ))}
              </select>
            </label>
            <div className="flex gap-2">
              <button
                type="button"
                onClick={() => setRunMode("universe")}
                className={`px-3 py-1.5 rounded-lg border text-xs ${runMode === "universe" ? "border-indigo-500/50 bg-indigo-500/10 text-indigo-200" : "border-[var(--border)]"}`}
              >
                Full universe
              </button>
              <button
                type="button"
                onClick={() => setRunMode("sector")}
                className={`px-3 py-1.5 rounded-lg border text-xs ${runMode === "sector" ? "border-indigo-500/50 bg-indigo-500/10 text-indigo-200" : "border-[var(--border)]"}`}
              >
                Single sector
              </button>
            </div>
            {runMode === "sector" && (
              <label className="text-sm text-[var(--text-dim)]">
                Sector
                <select
                  value={sectorFilter}
                  onChange={(e) => setSectorFilter(e.target.value)}
                  className="block mt-1 bg-[var(--bg)] border border-[var(--border)] rounded-lg px-2 py-1.5 text-sm min-w-[180px]"
                >
                  <option value="">Select sector…</option>
                  {sectors.map((s) => (
                    <option key={s} value={s}>
                      {s}
                    </option>
                  ))}
                </select>
              </label>
            )}
          </div>

          {labeling ? (
            <div
              className={`text-xs rounded-lg px-3 py-2 border ${
                labeling.labels_ready
                  ? "border-emerald-500/30 bg-emerald-500/10 text-emerald-200"
                  : "border-amber-500/30 bg-amber-500/10 text-amber-200"
              }`}
            >
              {labeling.labels_ready
                ? `Labels ready: ${labeling.labeled_count}/${labeling.total_tickers} tickers (${labeling.label_pct}%) — precision metrics valid.`
                : `Eval window pending: ${labeling.labeled_count ?? 0}/${labeling.total_tickers ?? "?"} labeled. ${labeling.guidance ?? ""}`}
            </div>
          ) : null}

          <JobPanel
            mode={runMode === "sector" ? "sector" : "backtest"}
            date={date}
            sector={sectorFilter}
            profile={profile}
            onComplete={onRefresh}
          />
        </Card>

        {/* Registry explorer */}
        <section>
          <SectionLabel>
            <Grid3X3 className="w-4 h-4" /> Registry runs
          </SectionLabel>
          <div className="flex flex-wrap items-center gap-x-4 gap-y-2 text-xs border border-[var(--border)] rounded-lg px-3 py-2.5 bg-[var(--bg-card)] mb-3">
            <span className="text-[var(--text-dim)]">Signal date</span>
            <select
              className="bg-[var(--bg)] border border-[var(--border)] rounded px-2 py-0.5"
              value={signalFilter}
              onChange={(e) => setSignalFilter(e.target.value)}
            >
              <option value="">All dates</option>
              {signalDates.map((d) => (
                <option key={d} value={d}>
                  {d}
                </option>
              ))}
            </select>
            <span className="text-[var(--text-dim)]">Sector</span>
            <select
              className="bg-[var(--bg)] border border-[var(--border)] rounded px-2 py-0.5 max-w-[180px]"
              value={sectorFilter}
              onChange={(e) => setSectorFilter(e.target.value)}
            >
              <option value="">All sectors</option>
              {sectors.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
            {filteredRuns.length > 0 && (
              <>
                <span className="text-[var(--text-dim)]">Run</span>
                <select
                  className="bg-[var(--bg)] border border-[var(--border)] rounded px-2 py-0.5 min-w-[240px]"
                  value={selectedRunKey}
                  onChange={(e) => setSelectedRunKey(e.target.value)}
                >
                  {filteredRuns.map((r) => (
                    <option key={r.run_key} value={r.run_key}>
                      {formatIngestedAt(r.ingested_at)} · {r.signal_date}
                      {r.sector ? ` · ${r.sector}` : ""} · {r.ticker_count}tk
                      {r.technical_precision_pct != null ? ` · ${r.technical_precision_pct}% prec` : ""}
                    </option>
                  ))}
                </select>
              </>
            )}
          </div>

          {loading && (
            <div className="flex items-center gap-2 text-[var(--text-dim)] text-sm">
              <Loader2 className="animate-spin w-4 h-4" /> Loading registry…
            </div>
          )}

          {!loading && !filteredRuns.length && (
            <Card className="text-center text-[var(--text-dim)] text-sm py-8">
              No runs for this filter. Run a backtest above, then Sync registry.
            </Card>
          )}

          {detail && (
            <>
              <div className="text-xs text-[var(--text-dim)] flex flex-wrap gap-x-3 gap-y-1 mb-3">
                {detail.sector && (
                  <span>
                    <strong className="text-[var(--text)]">{detail.sector}</strong>
                  </span>
                )}
                <span>signal {detail.signal_date}</span>
                <span>{detail.ticker_count} tickers</span>
                {detail.backtest_signal_profile && <span>{detail.backtest_signal_profile}</span>}
                {detail.ingested_at && <span>ran {formatIngestedAt(detail.ingested_at)}</span>}
              </div>

              <div className="border border-[var(--border)] rounded-lg overflow-hidden mb-4">
                <table className="w-full text-xs">
                  <thead>
                    <tr className="border-b border-[var(--border)] text-[var(--text-dim)] bg-[var(--bg-card)]">
                      <th className="text-left p-2.5 font-normal">Agent</th>
                      {BUCKETS.map((b) => (
                        <th key={b} className="p-2.5 font-normal text-center w-16">
                          {b}
                        </th>
                      ))}
                      <th className="p-2.5 font-normal text-center">Prec%</th>
                    </tr>
                  </thead>
                  <tbody>
                    {matrixRows.map(({ id, met }) => (
                      <tr
                        key={id}
                        className={`border-b border-[var(--border)]/50 ${activeAgent === id ? "bg-emerald-500/5" : ""}`}
                      >
                        <td className="p-2.5 font-medium">{AGENT_LABELS[id] || id}</td>
                        {BUCKETS.map((bucket) => {
                          const count =
                            bucket === "TP"
                              ? met.TP ?? 0
                              : bucket === "FP"
                                ? met.FP ?? 0
                                : bucket === "TN"
                                  ? met.TN ?? 0
                                  : met.FN ?? 0;
                          const selected = activeAgent === id && activeBucket === bucket && count > 0;
                          return (
                            <td key={bucket} className="p-1 text-center">
                              <button
                                type="button"
                                disabled={count === 0}
                                onClick={() => {
                                  setActiveAgent(id);
                                  setActiveBucket(bucket);
                                }}
                                className={`w-full rounded py-1.5 font-mono tabular-nums transition-colors ${
                                  count === 0
                                    ? "text-zinc-600 cursor-default"
                                    : selected
                                      ? BUCKET_COLORS[bucket]
                                      : "hover:bg-white/[0.06] text-[var(--text)]"
                                }`}
                              >
                                {count}
                              </button>
                            </td>
                          );
                        })}
                        <td className="p-2.5 text-center font-mono text-emerald-300">
                          {met.precision_pct != null ? `${met.precision_pct}%` : "—"}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
                <p className="text-[10px] text-[var(--text-dim)] px-2.5 py-1.5 border-t border-[var(--border)]">
                  Click a cell to drill down tickers. Focus on cutting FP (false positives) while preserving TP accuracy.
                </p>
              </div>

              <section className={`rounded-lg border p-3 ${BUCKET_COLORS[activeBucket]}`}>
                <h2 className="text-sm font-medium mb-2">
                  {BUCKET_LABELS[activeBucket]} · {AGENT_LABELS[activeAgent] || activeAgent}
                  <span className="font-mono ml-2 opacity-80">
                    {drillTickers.length}/{bucketCount}
                  </span>
                </h2>
                {drillTickers.length === 0 ? (
                  <p className="text-xs opacity-80">No tickers in this cell.</p>
                ) : (
                  <div className="overflow-x-auto">
                    <table className="w-full text-xs">
                      <thead>
                        <tr className="border-b border-current/20 opacity-70">
                          <th className="p-2 text-left">Ticker</th>
                          <th className="p-2">Sector</th>
                          <th className="p-2">Phoenix</th>
                          <th className="p-2">Score</th>
                          <th className="p-2">Target hit</th>
                          <th className="p-2">Entry</th>
                          <th className="p-2">Stop</th>
                          <th className="p-2">Target</th>
                        </tr>
                      </thead>
                      <tbody>
                        {drillTickers.map((t) => (
                          <tr key={t.ticker} className="border-b border-current/10">
                            <td className="p-2 font-mono font-semibold">{t.ticker}</td>
                            <td className="p-2 opacity-80">{t.sector ?? "—"}</td>
                            <td className="p-2">{t.phoenix_signal ?? "—"}</td>
                            <td className="p-2 font-mono">{t.phoenix_score?.toFixed?.(1) ?? "—"}</td>
                            <td className="p-2">
                              {t.target_hit === true ? "✓" : t.target_hit === false ? "✗" : "—"}
                            </td>
                            <td className="p-2 font-mono">{t.entry_price?.toFixed?.(2) ?? "—"}</td>
                            <td className="p-2 font-mono">{t.stop_price?.toFixed?.(2) ?? "—"}</td>
                            <td className="p-2 font-mono">
                              {t.backtest_target_price?.toFixed?.(2) ?? t.target_t1?.toFixed?.(2) ?? "—"}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </section>
            </>
          )}
        </section>

        {/* Phoenix precision slice (labeled dates only) */}
        {labeling?.labels_ready && sliceMatrix && (
          <section>
            <SectionLabel>
              <Target className="w-4 h-4" /> Phoenix precision tuning
            </SectionLabel>
            <ConfusionMatrixPanel
              metrics={sliceMatrix}
              minScore={minScore}
              includeWatch={includeWatch}
              onMinScore={setMinScore}
              onIncludeWatch={setIncludeWatch}
              fpCount={sliceMatrix.FP}
              fnCount={sliceMatrix.FN}
              precisionPct={sliceMatrix.precision_pct}
              recallPct={sliceMatrix.recall_pct}
            />
            <p className="text-xs text-[var(--text-dim)] mt-2">
              Raise min_score to cut false positives. Enable WATCH to recover missed winners (FN).
            </p>
          </section>
        )}
      </div>
    </>
  );
}
