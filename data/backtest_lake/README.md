# Backtest Data Lake

Permanent, append-only research corpus for MyTradingSpace backtest runs. This is
**not** the same thing as `data/output/trading_runs/` — that folder mirrors only
the current/recent operational runs the dashboard reads and can be reset without
losing history. This folder is the history.

## Layout

```
data/backtest_lake/
  runs/
    unified_master_<signal_date>/
      master_pilot.json      # raw per-ticker rows: signals, scores, target_hit,
                              # confusion_matrix block (per-agent, may be stale —
                              # recompute from raw ticker rows, never trust it blindly)
  README.md                  # this file (tracked in git)
```

`runs/` itself is gitignored (large, regenerable-in-principle data) but persists on
disk indefinitely — nothing in the normal pipeline deletes from here. Only delete
manually and deliberately.

## Why this exists

1. **Point-in-time integrity** — every run only used data available on or before
   its `signal_date`; forward prices are used solely for outcome labeling
   (`target_hit`). Safe to treat as a genuine historical record, not a live cache.
2. **Long-horizon queries** — "how did Phoenix BUY precision trend over 2024–2025"
   should be answerable without re-running anything, by reading every
   `master_pilot.json` under `runs/`.
3. **Future model training** — raw per-ticker rows (technical indicators, agent
   signals, realized outcomes) are kept in plain JSON specifically so a future
   pipeline (including training an LLM or other model on this data) can bulk-load
   them without depending on the SQLite registry schema, which is dashboard-shaped
   and may change.

## Campaign log

| Started | Campaign | Dates | Eval days | Universe | Mode | Script |
|---|---|---|---|---|---|---|
| 2026-07-13 | 2024–2025 monthly sweep | 48 (2/month) | 18 | halal_tickers_clean.json (537 tickers) | technical-only (Phoenix + all strategy agents, no FA/macro/news) | `scripts/backtests/run_backtest_lake_campaign.py` |

## pre_refactor_2026-07-13_baseline/

12 of the 48 dates above completed before the 2026-07-13 Phoenix refactor
(Stage 2 stopped being a hard gate; entry/risk now compute for every stage;
Darvas Box/Gap-Up/Pocket Pivot entry mapping added; 52w-low gate loosened
50%→30%). Moved out of `runs/` so they never silently mix with post-refactor
data under the same signal_date — the code that produced them no longer
exists. Keep as a labeled "before" comparison point only; do not treat as
representative of current Phoenix behavior.
