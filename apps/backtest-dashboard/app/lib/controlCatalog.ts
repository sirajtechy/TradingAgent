/** Workflow definitions for the Research Lab Command Center. */

export type FieldType = "date" | "text" | "number" | "select" | "checkbox" | "multiselect";

export type WorkflowField = {
  id: string;
  label: string;
  type: FieldType;
  default?: string | number | boolean;
  placeholder?: string;
  options?: { value: string; label: string }[];
  required?: boolean;
  help?: string;
};

export type ResultLink = {
  label: string;
  href: string;
};

export type WorkflowDef = {
  id: string;
  category: "daily" | "backtest" | "analyze" | "agents" | "system";
  title: string;
  description: string;
  cliHint: string;
  longRunning: boolean;
  estimatedMin?: number;
  fields: WorkflowField[];
  /** Build argv after `python -m cli` or direct python args; or shellCommand for bash pipelines */
  buildCommand: (
    params: Record<string, unknown>,
    root: string,
  ) => { argv: string[]; cwd: string; shell?: boolean; shellCommand?: string };
  resultLinks: (params: Record<string, unknown>) => ResultLink[];
};

function todayIso(): string {
  return new Date().toISOString().slice(0, 10);
}

function ydayIso(): string {
  const d = new Date();
  d.setDate(d.getDate() - 1);
  return d.toISOString().slice(0, 10);
}

export const WORKFLOW_CATEGORIES = [
  { id: "daily", label: "Daily ops", color: "emerald" },
  { id: "backtest", label: "Backtests", color: "indigo" },
  { id: "analyze", label: "Analyze", color: "violet" },
  { id: "agents", label: "Agents", color: "amber" },
  { id: "system", label: "System", color: "zinc" },
] as const;

export const AGENT_OPTIONS = [
  { value: "macro", label: "Macro (FRED)" },
  { value: "market_summary", label: "Market summary" },
  { value: "phoenix", label: "Phoenix" },
  { value: "fundamental", label: "Fundamental" },
  { value: "news", label: "News" },
  { value: "insider", label: "Insider (EDGAR)" },
  { value: "sentiment", label: "Sentiment" },
  { value: "geopolitics", label: "Geopolitics" },
];

export const FUSION_OPTIONS = [
  { value: "full", label: "Full (8 agents)" },
  { value: "phoenix-fa", label: "Phoenix + FA" },
  { value: "phoenix", label: "Phoenix only" },
  { value: "fundamental", label: "Fundamental only" },
];

function mtsCli(args: string[]): { argv: string[]; cwd: string } {
  return { argv: ["-m", "cli", ...args], cwd: "" };
}

function pipelines(args: string[]): { argv: string[]; cwd: string } {
  return { argv: ["-m", "pipelines", ...args], cwd: "" };
}

export const WORKFLOWS: WorkflowDef[] = [
  {
    id: "daily_ops_full",
    category: "daily",
    title: "Autonomous daily ops (full)",
    description:
      "Today's active CLI flow: spec validate → daily backtest → registry sync → buy brief → Chief summary → Trading Desk build.",
    cliHint: "bash scripts/autonomous_daily.sh YYYY-MM-DD && ./bin/mts desk build --date YYYY-MM-DD",
    longRunning: true,
    estimatedMin: 20,
    fields: [{ id: "date", label: "Signal date", type: "date", default: todayIso(), required: true }],
    buildCommand: (p, root) => {
      const date = String(p.date || todayIso());
      return {
        argv: [],
        cwd: root,
        shellCommand: `bash "${root}/scripts/autonomous_daily.sh" "${date}" && "${root}/bin/mts" desk build --date "${date}"`,
      };
    },
    resultLinks: (p) => [
      { label: "Backtest Lab", href: "/backtest-lab" },
      { label: "Trading Desk", href: "/desk" },
      { label: "Chief brief", href: "/research/chief" },
    ],
  },
  {
    id: "autonomous_daily",
    category: "daily",
    title: "Autonomous daily (backtest only)",
    description: "Same as scripts/autonomous_daily.sh — backtest, sync, export, buy brief, Chief. No desk rebuild.",
    cliHint: "bash scripts/autonomous_daily.sh YYYY-MM-DD",
    longRunning: true,
    estimatedMin: 18,
    fields: [{ id: "date", label: "Signal date", type: "date", default: todayIso(), required: true }],
    buildCommand: (p, root) => ({
      argv: [`${root}/scripts/autonomous_daily.sh`, String(p.date || todayIso())],
      cwd: root,
    }),
    resultLinks: (p) => [
      { label: "Overview (BUY/WATCH)", href: `/research?date=${p.date || todayIso()}` },
      { label: "Chief brief", href: "/research/chief" },
      { label: "Backtest registry", href: "/research/backtests" },
    ],
  },
  {
    id: "desk_build",
    category: "daily",
    title: "Rebuild Trading Desk",
    description: "Refresh market health + BUY/WATCH candidates from master_pilot for a signal date.",
    cliHint: "./bin/mts desk build --date YYYY-MM-DD",
    longRunning: false,
    estimatedMin: 1,
    fields: [{ id: "date", label: "Signal date", type: "date", default: todayIso(), required: true }],
    buildCommand: (p) => mtsCli(["desk", "build", "--date", String(p.date || todayIso())]),
    resultLinks: () => [{ label: "Trading Desk", href: "/desk" }],
  },
  {
    id: "daily",
    category: "daily",
    title: "Daily pipeline",
    description: "Unified all-sector pilot → technical PASS → BUY excel → notify. Your main pre-market run.",
    cliHint: "./bin/mts daily --date YYYY-MM-DD",
    longRunning: true,
    estimatedMin: 15,
    fields: [
      { id: "date", label: "Signal date", type: "date", default: todayIso(), required: true },
      { id: "eval_days", label: "Eval days", type: "number", default: 15 },
      { id: "no_telegram", label: "Skip Telegram notify", type: "checkbox", default: false },
    ],
    buildCommand: (p) => {
      const args = ["daily", "--date", String(p.date || todayIso()), "--eval-days", String(p.eval_days ?? 15)];
      if (p.no_telegram) args.push("--no-telegram");
      return mtsCli(args);
    },
    resultLinks: (p) => [
      { label: "Overview (BUY/WATCH)", href: "/research" },
      { label: "Backtest registry", href: "/research/backtests" },
      { label: "BUY/WATCH deep analyze", href: `/research/analyze/watchlist?date=${p.date || todayIso()}` },
    ],
  },
  {
    id: "unified",
    category: "backtest",
    title: "Parallel universe backtest",
    description:
      "All halal sectors in parallel → merged master_pilot.json. Uses run_master_data_parallel_pilot (technical_recall default).",
    cliHint: "./bin/mts unified --date YYYY-MM-DD --backtest-signal-profile technical_recall",
    longRunning: true,
    estimatedMin: 25,
    fields: [
      { id: "date", label: "Signal date", type: "date", default: ydayIso(), required: true },
      {
        id: "backtest_signal_profile",
        label: "Signal profile",
        type: "select",
        default: "technical_recall",
        options: [
          { value: "technical_recall", label: "technical_recall (full stack)" },
          { value: "phoenix_recall", label: "phoenix_recall" },
          { value: "enrichment_strict", label: "enrichment_strict (precision)" },
          { value: "phoenix_watch_bull", label: "phoenix_watch_bull" },
          { value: "phoenix_buy_only", label: "phoenix_buy_only" },
        ],
      },
    ],
    buildCommand: (p, root) => {
      const date = String(p.date || ydayIso());
      const profile = String(p.backtest_signal_profile || "technical_recall");
      const py = `${root}/.venv/bin/python`;
      const pilot = `${root}/scripts/backtests/run_master_data_parallel_pilot.py`;
      const master = `${root}/data/input/master_data/halal_sector_full_universe.json`;
      const merged = `${root}/data/output/trading_runs/unified_master_${date}/master_pilot.json`;
      return {
        argv: [],
        cwd: root,
        shellCommand:
          `set -a && [ -f "${root}/.env" ] && source "${root}/.env"; set +a; ` +
          `"${py}" -u "${pilot}" --signal-date "${date}" --master-json "${master}" ` +
          `--merged-output "${merged}" --backtest-signal-profile "${profile}" ` +
          `--sector-jobs 11 --workers 8 --period-workers 2 --cleanup-staging && ` +
          `"${root}/bin/mts" backtest sync`,
      };
    },
    resultLinks: (p) => [
      { label: "Backtest Lab", href: "/backtest-lab" },
      { label: "Registry drilldown", href: "/research/backtests" },
      { label: "Phoenix pilot", href: "/research/phoenix" },
    ],
  },
  {
    id: "sector",
    category: "backtest",
    title: "Single-sector pilot",
    description: "Labeled backtest for one halal sector → master_pilot.json + confusion matrix.",
    cliHint: './bin/mts sector --sector "Information Technology" --date YYYY-MM-DD',
    longRunning: true,
    estimatedMin: 8,
    fields: [
      { id: "sector", label: "Sector", type: "select", required: true, options: [] },
      { id: "date", label: "Signal date", type: "date", default: ydayIso(), required: true },
      { id: "eval_days", label: "Eval days", type: "number", default: 15 },
      {
        id: "backtest_signal_profile",
        label: "Backtest signal profile",
        type: "select",
        default: "phoenix_recall",
        options: [
          { value: "phoenix_recall", label: "phoenix_recall (Phoenix layer)" },
          { value: "technical_recall", label: "technical_recall (full stack recall)" },
          { value: "enrichment_strict", label: "enrichment_strict (live parity)" },
          { value: "phoenix_watch_bull", label: "phoenix_watch_bull" },
          { value: "phoenix_buy_only", label: "phoenix_buy_only" },
        ],
        help: "Controls confusion-matrix labeling; live gate unchanged.",
      },
    ],
    buildCommand: (p) =>
      mtsCli([
        "sector",
        "--sector",
        String(p.sector),
        "--date",
        String(p.date || ydayIso()),
        "--eval-days",
        String(p.eval_days ?? 15),
        "--backtest-signal-profile",
        String(p.backtest_signal_profile || "phoenix_recall"),
      ]),
    resultLinks: () => [
      { label: "Backtest registry", href: "/research/backtests" },
      { label: "Trading runs", href: "/research/runs" },
    ],
  },
  {
    id: "labeled_tickers",
    category: "backtest",
    title: "Ticker backtest (labeled window)",
    description: "Phoenix+FA (+ optional intelligence agents) on explicit tickers with target-hit labels.",
    cliHint: "run_halal_sector_month_pilot.py --tickers AAPL,MSFT --signal-date …",
    longRunning: true,
    estimatedMin: 5,
    fields: [
      { id: "tickers", label: "Tickers (comma-separated)", type: "text", placeholder: "AAPL,MSFT,NVDA", required: true },
      { id: "date", label: "Signal date", type: "date", default: ydayIso(), required: true },
      { id: "eval_days", label: "Eval days", type: "number", default: 15 },
      {
        id: "backtest_signal_profile",
        label: "Backtest signal profile",
        type: "select",
        default: "phoenix_recall",
        options: [
          { value: "phoenix_recall", label: "phoenix_recall (Phoenix layer)" },
          { value: "technical_recall", label: "technical_recall (full stack recall)" },
          { value: "enrichment_strict", label: "enrichment_strict (live parity)" },
          { value: "phoenix_watch_bull", label: "phoenix_watch_bull" },
          { value: "phoenix_buy_only", label: "phoenix_buy_only" },
        ],
      },
      { id: "intelligence", label: "Include intelligence agents (PIT-gated)", type: "checkbox", default: false },
    ],
    buildCommand: (p, root) => ({
      argv: [
        `${root}/scripts/backtests/run_halal_sector_month_pilot.py`,
        "--tickers",
        String(p.tickers).replace(/\s/g, ""),
        "--signal-date",
        String(p.date || ydayIso()),
        "--eval-days",
        String(p.eval_days ?? 15),
        "--single-master-json",
        "--workers",
        "4",
        "--backtest-signal-profile",
        String(p.backtest_signal_profile || "phoenix_recall"),
        ...(p.intelligence ? ["--intelligence-agents"] : []),
      ],
      cwd: root,
    }),
    resultLinks: () => [
      { label: "Backtest registry", href: "/research/backtests" },
      { label: "Trading runs", href: "/research/runs" },
    ],
  },
  {
    id: "backtest_sync",
    category: "backtest",
    title: "Sync backtest registry",
    description: "Index all master_pilot.json artifacts into local SQLite for heatmaps.",
    cliHint: "./bin/mts backtest sync",
    longRunning: false,
    estimatedMin: 1,
    fields: [],
    buildCommand: () => mtsCli(["backtest", "sync"]),
    resultLinks: () => [{ label: "Backtest registry", href: "/research/backtests" }],
  },
  {
    id: "backtest_lake_campaign",
    category: "backtest",
    title: "Run backtest lake campaign",
    description:
      "Full halal universe, Phoenix + all strategy agents, technical-only. Leave dates blank for the full default sweep (48 dates, 2024-2025), or scope to a smaller window — e.g. set start/end to just Q1 2025 for a 3-month test. Idempotent — safe to re-run, skips dates already in the lake. ~4-5 min/date.",
    cliHint: "python scripts/backtests/run_backtest_lake_campaign.py --start-date ... --end-date ...",
    longRunning: true,
    estimatedMin: 240,
    fields: [
      {
        id: "start_date",
        label: "Start date",
        type: "date",
        help: "Leave blank for the default 2024-01-01",
      },
      {
        id: "end_date",
        label: "End date",
        type: "date",
        help: "Leave blank for the default 2025-12-31",
      },
      {
        id: "dates_per_month",
        label: "Dates per month",
        type: "select",
        default: "2",
        options: [
          { value: "1", label: "1 (the 1st)" },
          { value: "2", label: "2 (1st and 15th)" },
          { value: "3", label: "3 (1st, 10th, 20th)" },
        ],
      },
      { id: "force", label: "Re-run dates already in the lake", type: "checkbox", default: false },
    ],
    buildCommand: (p, root) => ({
      argv: [
        `${root}/scripts/backtests/run_backtest_lake_campaign.py`,
        ...(p.start_date ? ["--start-date", String(p.start_date)] : []),
        ...(p.end_date ? ["--end-date", String(p.end_date)] : []),
        ...(p.dates_per_month ? ["--dates-per-month", String(p.dates_per_month)] : []),
        ...(p.force ? ["--force"] : []),
      ],
      cwd: root,
    }),
    resultLinks: () => [{ label: "Backtest Lab", href: "/backtest-lab" }],
  },
  {
    id: "export_signals",
    category: "daily",
    title: "Export BUY/WATCH signals",
    description: "Reconcile Phoenix BUY/WATCH across trading runs → Excel + JSON.",
    cliHint: "./bin/mts export --to YYYY-MM-DD",
    longRunning: false,
    estimatedMin: 1,
    fields: [
      { id: "date_to", label: "End date", type: "date", default: ydayIso() },
      { id: "lookback_days", label: "Lookback days", type: "number", default: 14 },
    ],
    buildCommand: (p) =>
      mtsCli([
        "export",
        "--to",
        String(p.date_to || ydayIso()),
        "--lookback-days",
        String(p.lookback_days ?? 14),
      ]),
    resultLinks: () => [{ label: "Signals export", href: "/research/signals" }],
  },
  {
    id: "analyze_single",
    category: "analyze",
    title: "Deep analyze — one ticker",
    description: "Full fusion (Phoenix+FA+macro+news+insider+sentiment+geo) with optional breakdown export.",
    cliHint: "./bin/mts analyze --ticker AAPL --fusion full --refresh-context",
    longRunning: true,
    estimatedMin: 2,
    fields: [
      { id: "ticker", label: "Ticker", type: "text", placeholder: "AAPL", required: true },
      { id: "date", label: "Signal date", type: "date", default: ydayIso(), required: true },
      {
        id: "fusion",
        label: "Fusion mode",
        type: "select",
        default: "full",
        options: FUSION_OPTIONS,
      },
      { id: "refresh_context", label: "Refresh macro/market context", type: "checkbox", default: true },
      { id: "export_breakdown", label: "Export agent breakdown MD", type: "checkbox", default: true },
    ],
    buildCommand: (p) => {
      const args = [
        "analyze",
        "--ticker",
        String(p.ticker).toUpperCase(),
        "--date",
        String(p.date || ydayIso()),
        "--fusion",
        String(p.fusion || "full"),
      ];
      if (p.refresh_context) args.push("--refresh-context");
      if (p.export_breakdown) args.push("--export-breakdown");
      return mtsCli(args);
    },
    resultLinks: (p) => [
      {
        label: `View ${String(p.ticker || "").toUpperCase()} analyze`,
        href: `/research/analyze?ticker=${encodeURIComponent(String(p.ticker || "").toUpperCase())}`,
      },
    ],
  },
  {
    id: "analyze_watchlist",
    category: "analyze",
    title: "Deep analyze — BUY/WATCH batch",
    description: "Run full fusion on all BUY/WATCH tickers from today's master_pilot.",
    cliHint: "./bin/mts analyze --watchlist --fusion full --refresh-context",
    longRunning: true,
    estimatedMin: 10,
    fields: [
      { id: "date", label: "Signal date", type: "date", default: todayIso() },
      { id: "trade_focus", label: "Trade focus (score > 60)", type: "checkbox", default: false },
      { id: "max_tickers", label: "Max tickers", type: "number", placeholder: "Leave empty for all" },
      { id: "force", label: "Re-analyze cached", type: "checkbox", default: false },
    ],
    buildCommand: (p) => {
      const args = ["analyze", "--watchlist", "--fusion", "full", "--refresh-context", "--export-breakdown"];
      if (p.date) args.push("--date", String(p.date));
      if (p.trade_focus) args.push("--trade-focus");
      if (p.force) args.push("--force");
      if (p.max_tickers) args.push("--max-tickers", String(p.max_tickers));
      return mtsCli(args);
    },
    resultLinks: (p) => [
      { label: "BUY/WATCH dive", href: `/research/analyze/watchlist${p.date ? `?date=${p.date}` : ""}` },
      { label: "Overview", href: "/research" },
    ],
  },
  {
    id: "agent",
    category: "agents",
    title: "Run single agent",
    description: "Standalone agent JSON — useful for debugging macro, news, insider, etc.",
    cliHint: "./bin/mts agent insider --ticker AAPL --date YYYY-MM-DD",
    longRunning: false,
    estimatedMin: 1,
    fields: [
      { id: "agent_id", label: "Agent", type: "select", required: true, options: AGENT_OPTIONS },
      { id: "ticker", label: "Ticker (if required)", type: "text", placeholder: "AAPL" },
      { id: "date", label: "As-of date", type: "date", default: ydayIso() },
    ],
    buildCommand: (p) => {
      const args = ["agent", String(p.agent_id), "--date", String(p.date || ydayIso())];
      if (p.ticker) args.push("--ticker", String(p.ticker).toUpperCase());
      return mtsCli(args);
    },
    resultLinks: (p) => {
      const links: ResultLink[] = [];
      if (p.ticker) {
        links.push({
          label: "Deep analyze page",
          href: `/research/analyze?ticker=${encodeURIComponent(String(p.ticker).toUpperCase())}`,
        });
      }
      links.push({ label: "Overview", href: "/research" });
      return links;
    },
  },
  {
    id: "context",
    category: "agents",
    title: "Refresh session context",
    description: "Run macro + market_summary and cache for full-fusion analyze.",
    cliHint: "./bin/mts context --date YYYY-MM-DD",
    longRunning: false,
    estimatedMin: 1,
    fields: [{ id: "date", label: "As-of date", type: "date", default: ydayIso() }],
    buildCommand: (p) => mtsCli(["context", "--date", String(p.date || ydayIso())]),
    resultLinks: () => [{ label: "Overview", href: "/research" }],
  },
  {
    id: "config_validate",
    category: "system",
    title: "Validate .env config",
    description: "Check API keys and data-source flags before a long backtest.",
    cliHint: "./bin/mts config validate --json",
    longRunning: false,
    estimatedMin: 1,
    fields: [],
    buildCommand: () => mtsCli(["config", "validate", "--json"]),
    resultLinks: () => [],
  },
];

export function getWorkflow(id: string): WorkflowDef | undefined {
  return WORKFLOWS.find((w) => w.id === id);
}
