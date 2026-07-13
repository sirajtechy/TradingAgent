# Tasks — Siraj Platform (2.0)

## T-SJ-001 Scaffold API + UI

- [x] FastAPI siraj-api with CORS
- [x] React siraj-ui with v1 design tokens
- [x] `./bin/mts siraj dev`

## T-SJ-002 Backtest engine

- [x] `services/backtest_engine.py` — runs, drilldown, labeling
- [x] Registry endpoints on `/api/v1/backtest/runs/*`
- [x] Profile picker (technical_recall, enrichment_strict, etc.)

## T-SJ-003 UI-driven jobs

- [x] Parallel backtest job with sector progress bar
- [x] Sector backtest job
- [x] JobPanel: stages, logs, stop
- [x] `progress_json` on jobs table

## T-SJ-004 Backtest Lab UI

- [x] Registry run explorer + filters
- [x] Per-agent confusion matrix (clickable cells)
- [x] FP/FN/TP/TN ticker drilldown table
- [x] Phoenix precision slice (labeled dates only)

## T-SJ-005 Today page fix

- [x] Remove misleading precision when labels immature
- [x] Labeling status card with link to Backtest Lab

## T-SJ-006 Archive v1

- [x] Remove v1 dashboard link from Siraj nav
- [ ] Move `apps/backtest-dashboard/` to `archive/ui-v1/` (deferred — parity check)

## Validates

- R-SJ-001 through R-SJ-005
- Inherits R-BT-001, R-BT-003, R-BT-004 from backtest-evaluation
