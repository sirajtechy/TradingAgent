export type ConfusionBucket = "TP" | "FP" | "TN" | "FN" | "NEUTRAL" | "UNLABELED";

export const BUCKET_LABELS: Record<ConfusionBucket, string> = {
  TP: "True positive",
  FP: "False positive",
  TN: "True negative",
  FN: "False negative",
  NEUTRAL: "Neutral / abstain",
  UNLABELED: "Unlabeled",
};

export const BUCKET_COLORS: Record<ConfusionBucket, string> = {
  TP: "text-emerald-400 border-emerald-500/40 bg-emerald-500/10",
  FP: "text-orange-300 border-orange-500/40 bg-orange-500/10",
  TN: "text-cyan-300 border-cyan-500/40 bg-cyan-500/10",
  FN: "text-red-400 border-red-500/40 bg-red-500/10",
  NEUTRAL: "text-zinc-400 border-zinc-500/40 bg-zinc-500/10",
  UNLABELED: "text-zinc-500 border-zinc-600/40 bg-zinc-800/40",
};

export type AgentMetrics = {
  TP?: number;
  FP?: number;
  TN?: number;
  FN?: number;
  precision_pct?: number | null;
  recall_pct?: number | null;
};

export type TickerDrilldownRow = {
  ticker: string;
  sector?: string | null;
  signal?: string;
  phoenix_signal?: string | null;
  phoenix_score?: number | null;
  target_hit?: boolean | null;
  entry_price?: number | null;
  stop_price?: number | null;
  target_t1?: number | null;
  target_t2?: number | null;
  backtest_target_price?: number | null;
};
