export const AGENT_LABELS: Record<string, string> = {
  technical: "Technical",
  phoenix: "Phoenix",
  fusion: "Fusion (CWAF)",
  minervini: "Minervini",
  moglen: "Moglen",
  breitstein: "Breitstein",
  mcintosh: "McIntosh",
  elder: "Elder",
  fusion_full: "Fusion full",
};

export const TECHNICAL_AGENTS = [
  "phoenix",
  "minervini",
  "moglen",
  "breitstein",
  "mcintosh",
  "technical",
  "fusion",
] as const;

export const BACKTEST_PROFILES = [
  { id: "technical_recall", label: "Technical recall (full stack)" },
  { id: "phoenix_recall", label: "Phoenix recall" },
  { id: "enrichment_strict", label: "Enrichment strict (precision)" },
  { id: "phoenix_watch_bull", label: "Phoenix WATCH + BUY" },
  { id: "phoenix_buy_only", label: "Phoenix BUY only" },
];

export function formatIngestedAt(iso?: string | null): string {
  if (!iso) return "—";
  try {
    const d = new Date(iso.replace("Z", "+00:00"));
    return d.toLocaleString(undefined, { month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" });
  } catch {
    return iso.slice(0, 16);
  }
}
