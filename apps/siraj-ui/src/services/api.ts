const BASE = "/api/v1";

async function req<T>(path: string, init?: RequestInit): Promise<T> {
  const r = await fetch(`${BASE}${path}`, {
    ...init,
    headers: { "Content-Type": "application/json", ...(init?.headers || {}) },
  });
  const data = await r.json();
  if (!r.ok) throw new Error(data.detail || data.error || "Request failed");
  return data as T;
}

export type JobProgress = {
  phase?: string;
  total_sectors?: number;
  sectors_done?: number;
  sector_pct?: number;
  tickers_merged?: number;
  sector_names_done?: string[];
  events?: { type: string; label: string }[];
};

export type Job = {
  id: string;
  workflow_id: string;
  title: string;
  status: string;
  current_step?: string;
  log_tail?: string;
  error?: string;
  progress?: JobProgress;
  params?: Record<string, unknown>;
};

export type RegistryRun = {
  run_key: string;
  signal_date: string;
  ingested_at: string;
  run_type: string;
  ticker_count: number;
  sector?: string | null;
  backtest_signal_profile?: string | null;
  technical_tp?: number | null;
  technical_fp?: number | null;
  technical_fn?: number | null;
  technical_precision_pct?: number | null;
  has_labels?: boolean;
};

export type RunDetail = {
  run_key: string;
  signal_date: string;
  ingested_at?: string;
  ticker_count: number;
  sector?: string | null;
  backtest_signal_profile?: string | null;
  confusion_matrix?: {
    cumulative?: {
      by_agent?: Record<string, { TP?: number; FP?: number; TN?: number; FN?: number; precision_pct?: number }>;
    };
  };
  tickers?: Record<string, Record<string, unknown>>;
};

export const api = {
  health: () => req<{ ok: boolean }>("/health"),
  today: (date?: string) => req<Record<string, unknown>>(`/today${date ? `?date=${date}` : ""}`),
  universe: () => req<{ ok: boolean; sectors: Record<string, string[]>; total: number }>("/universe"),
  signals: (date?: string) => req<Record<string, unknown>>(`/signals${date ? `?date=${date}` : ""}`),
  chief: (date?: string) => req<Record<string, unknown>>(`/chief${date ? `?date=${date}` : ""}`),
  desk: (date?: string) => req<Record<string, unknown>>(`/desk${date ? `?date=${date}` : ""}`),
  analyze: (ticker: string, date?: string) =>
    req<Record<string, unknown>>(`/analyze/${ticker}${date ? `?date=${date}` : ""}`),
  backtestProfiles: () => req<{ profiles: { id: string; label: string }[] }>("/backtest/profiles"),
  backtestRuns: (params?: { limit?: number; signal_date?: string; sector?: string; profile?: string }) => {
    const q = new URLSearchParams();
    if (params?.limit) q.set("limit", String(params.limit));
    if (params?.signal_date) q.set("signal_date", params.signal_date);
    if (params?.sector) q.set("sector", params.sector);
    if (params?.profile) q.set("profile", params.profile);
    const qs = q.toString();
    return req<{ ok: boolean; runs: RegistryRun[]; sectors: string[]; signal_dates: string[] }>(
      `/backtest/runs${qs ? `?${qs}` : ""}`,
    );
  },
  backtestRun: (runKey: string) =>
    req<{ ok: boolean; run: RunDetail; agents: string[] }>(`/backtest/runs/${encodeURIComponent(runKey)}`),
  backtestDrilldown: (runKey: string, agent: string, bucket: string) =>
    req<{ ok: boolean; tickers: TickerDrilldownRow[]; count: number }>(
      `/backtest/runs/${encodeURIComponent(runKey)}/drilldown?agent=${agent}&bucket=${bucket}`,
    ),
  labeling: (date: string) => req<Record<string, unknown>>(`/backtest/labeling?date=${date}`),
  confusion: (date: string) => req<Record<string, unknown>>(`/backtest/confusion?date=${date}`),
  confusionSlice: (date: string, minScore: number, includeWatch: boolean) =>
    req<Record<string, unknown>>("/backtest/confusion/slice", {
      method: "POST",
      body: JSON.stringify({ date, min_score: minScore, include_watch: includeWatch }),
    }),
  latestLabeledDate: () => req<{ ok: boolean; date?: string; labeling?: Record<string, unknown> }>("/backtest/latest-labeled"),
  jobs: () => req<{ jobs: Job[] }>("/jobs"),
  job: (id: string) => req<{ job: Job }>(`/jobs/${id}`),
  startDaily: (date: string, profile = "technical_recall") =>
    req<{ ok: boolean; job: Job }>("/jobs/daily", { method: "POST", body: JSON.stringify({ date, profile }) }),
  startBacktest: (date: string, profile = "technical_recall", sector_jobs = 11, workers = 8) =>
    req<{ ok: boolean; job: Job }>("/jobs/backtest/unified", {
      method: "POST",
      body: JSON.stringify({ date, profile, sector_jobs, workers }),
    }),
  startSectorBacktest: (date: string, sector: string, profile = "technical_recall") =>
    req<{ ok: boolean; job: Job }>("/jobs/backtest/sector", {
      method: "POST",
      body: JSON.stringify({ date, sector, profile }),
    }),
  stopJob: (id: string) => req<{ ok: boolean; job: Job }>(`/jobs/${id}/stop`, { method: "POST" }),
  registrySync: () => req<{ ok: boolean }>("/registry/sync", { method: "POST" }),
  opsSteps: () => req<{ steps: { id: string; label: string }[] }>("/ops/steps"),
  registryRuns: (limit = 20) =>
    req<{ ok: boolean; runs: RegistryRun[] }>(`/backtest/runs?limit=${limit}`),
};

export type TickerDrilldownRow = {
  ticker: string;
  sector?: string | null;
  phoenix_signal?: string | null;
  phoenix_score?: number | null;
  target_hit?: boolean | null;
  entry_price?: number | null;
  stop_price?: number | null;
  target_t1?: number | null;
  target_t2?: number | null;
  backtest_target_price?: number | null;
};

export function todayIso() {
  return new Date().toISOString().slice(0, 10);
}
