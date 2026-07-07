# Legacy dashboard (dormant)

Pre–Research Lab UI from September 2025 CWAF backtest exports. **Not wired** to `./bin/mts daily` or `master_pilot.json`.

Parked here for reference. Active dashboard lives under `app/research/`.

Contents:
- `page-legacy-home.tsx` — old `/` tabbed sidebar (Overview, Predictions, Agent Comparison, …)
- `components/` — OverviewPage, PredictionsTable, StockDetail, etc.
- `lib/` — static JSON loaders (`dashboard-data.json`, `prediction-data.json`)
- `data/` — frozen JSON snapshots
- `pages/sectors`, `pages/halal` — static sector/halal prediction pages
- `api/` — sectors-predictions and halal-predictions route handlers
