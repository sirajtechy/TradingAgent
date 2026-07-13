import { useCallback, useEffect, useState } from "react";
import { Activity, AlertTriangle, Loader2, RefreshCw } from "lucide-react";
import { Card, InternalLink, PageHeader, SectionLabel } from "../components/ui";
import { api, todayIso } from "../services/api";

function regimeLightClass(light?: string) {
  if (light === "green") return "bg-emerald-500 shadow-emerald-500/50";
  if (light === "yellow") return "bg-amber-400 shadow-amber-400/50";
  if (light === "red") return "bg-red-500 shadow-red-500/50";
  return "bg-zinc-500";
}

export default function TodayPage() {
  const [date, setDate] = useState(todayIso());
  const [data, setData] = useState<Record<string, unknown> | null>(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);

  const load = useCallback(
    (refresh = false) => {
      if (refresh) setRefreshing(true);
      else setLoading(true);
      api
        .today(date)
        .then(setData)
        .finally(() => {
          setLoading(false);
          setRefreshing(false);
        });
    },
    [date],
  );

  useEffect(() => {
    load();
  }, [load]);

  const regime = ((data?.health as Record<string, unknown>)?.regime || {}) as Record<string, unknown>;
  const counts = ((data?.candidates as Record<string, unknown>)?.counts || {}) as Record<string, number>;
  const labeling = (data?.labeling || {}) as {
    has_pilot?: boolean;
    labeled_count?: number;
    total_tickers?: number;
    label_pct?: number;
    labels_ready?: boolean;
    guidance?: string;
  };
  const cs = (data?.confusion_summary || {}) as {
    labels_ready?: boolean;
    guidance?: string;
    phoenix_buy_precision?: number | null;
    fp_count?: number | null;
    fn_count?: number | null;
  };

  return (
    <>
      <PageHeader
        title="Today"
        description="Market health and signal counts. Precision backtesting lives in Backtest Lab."
        actions={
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
            <InternalLink to="/">Backtest Lab →</InternalLink>
          </div>
        }
      />

      <div className="space-y-8">
        <Card>
          <label className="text-sm text-[var(--text-dim)]">
            Signal date{" "}
            <input
              type="date"
              value={date}
              onChange={(e) => setDate(e.target.value)}
              className="ml-2 bg-[var(--bg)] border border-[var(--border)] rounded-lg px-2 py-1.5 text-sm text-[var(--text)]"
            />
          </label>
        </Card>

        <Card className="border-indigo-500/30 bg-indigo-500/5 text-sm">
          <p className="text-indigo-200">
            All backtesting runs from the UI in{" "}
            <InternalLink to="/">Backtest Lab</InternalLink> — parallel sector jobs, registry sync, and per-agent
            confusion matrix drilldown. CLI backtests are deprecated for daily research.
          </p>
        </Card>

        {loading ? (
          <div className="flex items-center gap-2 text-[var(--text-dim)]">
            <Loader2 className="w-5 h-5 animate-spin" /> Loading…
          </div>
        ) : (
          <>
            <section>
              <SectionLabel>
                <Activity className="w-4 h-4" /> Market health
              </SectionLabel>
              <div className="grid md:grid-cols-3 gap-4">
                <Card>
                  <div className="flex items-center gap-3 mb-2">
                    <div className={`w-4 h-4 rounded-full shadow-lg ${regimeLightClass(regime.light as string)}`} />
                    <span className="font-semibold capitalize">{String(regime.state || "unknown").replace(/_/g, " ")}</span>
                  </div>
                  <div className="text-3xl font-bold tabular-nums">{String(regime.exposure_pct ?? "—")}%</div>
                  <div className="text-xs text-[var(--text-dim)]">Recommended exposure</div>
                </Card>
                <Card>
                  <div className="text-xs uppercase text-[var(--text-dim)]">BUY</div>
                  <div className="text-3xl font-bold text-emerald-400">{counts.buy ?? 0}</div>
                </Card>
                <Card>
                  <div className="text-xs uppercase text-[var(--text-dim)]">WATCH</div>
                  <div className="text-3xl font-bold text-amber-400">{counts.watch ?? 0}</div>
                </Card>
              </div>
            </section>

            <section>
              <SectionLabel>Labeling status</SectionLabel>
              <Card
                className={
                  cs.labels_ready
                    ? "border-emerald-500/30 bg-emerald-500/5"
                    : "border-amber-500/30 bg-amber-500/5"
                }
              >
                {labeling.has_pilot === false ? (
                  <div className="flex gap-2 text-amber-200 text-sm">
                    <AlertTriangle className="w-5 h-5 shrink-0" />
                    No master_pilot for {date}. Run backtest from Backtest Lab.
                  </div>
                ) : (
                  <div className="text-sm space-y-2">
                    <p>
                      {labeling.labeled_count ?? 0} / {labeling.total_tickers ?? "?"} tickers labeled (
                      {labeling.label_pct ?? 0}%)
                    </p>
                    {!cs.labels_ready && (
                      <p className="text-amber-200 text-xs">{String(cs.guidance || labeling.guidance || "")}</p>
                    )}
                    {cs.labels_ready && (
                      <p className="text-emerald-300 text-xs">
                        Phoenix BUY precision (≥75): {cs.phoenix_buy_precision ?? "—"}% · FP: {cs.fp_count ?? 0} · FN:{" "}
                        {cs.fn_count ?? 0}
                        {" · "}
                        <InternalLink to="/">Full matrix in Backtest Lab</InternalLink>
                      </p>
                    )}
                  </div>
                )}
              </Card>
            </section>

            {!data?.master_pilot && (
              <div className="rounded-xl border border-amber-500/30 bg-amber-500/10 p-4 text-amber-200 text-sm flex gap-2">
                <AlertTriangle className="w-5 h-5 shrink-0" />
                No master_pilot artifact. Use Backtest Lab to run parallel backtest.
              </div>
            )}
          </>
        )}
      </div>
    </>
  );
}
