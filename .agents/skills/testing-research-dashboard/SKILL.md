---
name: testing-research-dashboard
description: How to run and end-to-end test the Research Lab Next.js dashboard (apps/backtest-dashboard) in TradingAgent, including artifact-driven pages like /research/pnl that read JSON reports from data/output.
---

# Testing the Research Lab dashboard (apps/backtest-dashboard)

## Start the app
- `cd apps/backtest-dashboard && npm run dev -- -p 3055 > /tmp/dashboard-dev.log 2>&1 &` (or `./bin/mts dashboard` from repo root). Pages live under `/research/*`; APIs under `/api/research/*` and `/api/*`.
- `predev`/`prebuild` run `scripts/ensure-legacy-data.mjs`, which writes placeholder legacy JSON only when absent — a fresh clone starts fine without artifacts.
- Next.js 16.x: read `node_modules/next/dist/docs/` before judging framework behaviour (e.g. `useSearchParams` must be inside `<Suspense>`).

## Artifact-driven pages
Most pages render an empty state (or a red "Command failed" banner on `/research/backtests/verify`) when `data/output/trading_runs/` has no artifacts. That is the page's own handling, not a crash — distinguish it from a Next error overlay / "Application error".

`/research/pnl` reads `data/output/trading_runs/pnl/`:
- `latest.json` is a pointer `{ "latest": "<path to trade_outcomes_*.json>" }`; the API only serves files matching `^trade_outcomes_.*\.json$` via `path.basename` (traversal / `latest.json` -> 404 JSON, never 500).
- The report `<select>` only appears when >1 `trade_outcomes_*.json` exist. To test it, copy the existing report under a new `trade_outcomes_*.json` name, click **Refresh** (no reload needed). Edit a distinguishing value in the copy (`overall.win_rate_pct`, `verdict.label`) so the switch is visibly data-driven.
- Empty state: `mv data/output/trading_runs/pnl /tmp/pnl-bak`, reload; restore afterwards. Never commit anything under `data/`.
- If the currently selected file is deleted from disk, Refresh should fall back to the latest report (the page resets `file` when the API 404s and the file is no longer in `available`).

## Generating a report offline (no POLYGON_API_KEY)
- `./bin/mts pnl` needs `POLYGON_API_KEY` and exits 2 with `ERROR: POLYGON_API_KEY missing` otherwise — do not fabricate a key.
- Use the pipeline with a fake fetcher, mirroring `tests/test_trade_sim_pipeline.py`: set `core.io.export.ROOT` / `TRADING_RUNS_DIR` to a temp dir, write a `unified_master_<date>/master_pilot.json`, call `pipelines.trade_sim.run_trade_sim(fetch_bars=fake, output_dir=<tmp>/pnl, today=...)`. Run with `PYTHONPATH=<repo root>`. A signal whose fake bars are `None` produces a non-empty `unfilled_reasons`, which is the only way to exercise the "Unfilled signals" block in the UI (the smoke report has none). Breakdown bucket keys are `trades`, `win_rate_pct`, `expectancy_pct`, ... (not `n`).

## Verifying
- Browser console via devtools/`browser_console`; only React DevTools info + `[HMR] connected` / Fast Refresh logs are expected.
- `grep -iE "error|⨯" /tmp/dashboard-dev.log` for server-side errors; 404s from `/api/portfolio/allocation`, `/api/research/signals` etc. are expected when artifacts are absent.
- Sidebar `P&L simulation` is between `Signals export` and `Portfolio`; active-link highlight uses prefix matching, so `/research/backtests/verify` highlights both `Technical backtest` and `Polygon verify`.

## Devin Secrets Needed
- `POLYGON_API_KEY` — only for generating real `./bin/mts pnl` reports; UI testing works without it.
- Render deploy (`render.yaml`, `deploy/render/`) needs a Render account / API key; not testable without one.
