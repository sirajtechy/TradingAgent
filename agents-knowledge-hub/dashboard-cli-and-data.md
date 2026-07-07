# Dashboard, CLI & Data Universe

## Research Lab dashboard

**App path:** `apps/backtest-dashboard/`  
**Default URL:** http://localhost:3055

### Start / stop

```bash
./bin/mts dashboard -b          # build + background
./bin/mts dashboard             # dev mode (no build)
./bin/mts stop                  # stop background server
```

Log file: `data/output/trading_runs/logs/mts-dashboard-3055.log`

---

## Dashboard pages

| URL | Page | Purpose |
|-----|------|---------|
| `/research` | Research hub | Navigation to all research tools |
| `/research/backtests` | Technical Backtest Lab | Confusion matrix, agent heatmap, TP/FP/TN/FN drill-down |
| `/research/backtests/verify` | Verification | Artifact integrity checks |
| `/research/phoenix` | Phoenix pilot board | BUY/WATCH table, extension columns, winners filter |
| `/research/analyze` | Single-ticker analyze | Deep dive one ticker + date |
| `/research/analyze/watchlist` | Watchlist analyze | Batch analyze |
| `/research/signals` | Reconciled signals | After `./bin/mts export` |
| `/research/runs` | Run browser | Pick `unified_master_*` outputs |
| `/research/console` | Command Center | Launch sector/unified/daily jobs from UI |
| `/research/portfolio` | Portfolio research | Allocation views |
| `/research/scans` | Phoenix scans | Historical scan data |
| `/trading-runs` | Trading runs | Compare run bundles |

### Backtest Lab features

**Files:** `app/research/backtests/TechnicalBacktestLab.tsx`, `ConfusionDrilldownPanel.tsx`, `AgentMatrixHeatmap.tsx`, `TradeDrilldownTable.tsx`

- Filter runs by date, sector, run key
- Cumulative confusion matrix per agent
- Click TP/FP/TN/FN cells → ticker drill-down
- Agent × bucket heatmap
- Deep link via `?run=<artifact_path>`

### API routes

| Route | Purpose |
|-------|---------|
| `/api/research/backtests` | List runs from SQLite registry |
| `/api/research/backtests/[runKey]` | Single run payload |
| `/api/research/backtests/sync` | Trigger registry rescan |
| `/api/research/backtests/heatmap` | Agent heatmap data |
| `/api/research/backtests/verify` | Verification report |
| `/api/research/overview` | Research summary stats |
| `/api/trading-runs` | List trading run artifacts |
| `/api/trading-runs/compare` | Side-by-side run comparison |
| `/api/analyze` | On-demand ticker analysis |
| `/api/control/run` | Command Center job launcher |

Registry reader: `app/lib/backtestRegistry.ts`  
Master pilot parser: `app/lib/masterPilot.ts`  
Confusion bucketing: `app/lib/confusionBucket.ts`

---

## CLI (`./bin/mts`)

| Command | Purpose |
|---------|---------|
| `./bin/mts daily` | Full-universe technical backtest → master_pilot.json + BUY export + notify |
| `./bin/mts export` | Refresh reconciled BUY/WATCH list for dashboard |
| `./bin/mts dashboard [-b]` | Start Research Lab |
| `./bin/mts stop` | Stop background dashboard |
| `./bin/mts lab unified` | One-shot: backtest + dashboard |
| `./bin/mts lab sector --sector "..." --date YYYY-MM-DD` | Sector pilot + dashboard |
| `./bin/mts backtest sync` | Rescan artifacts into SQLite registry |
| `./bin/mts config validate` | Validate `.env` schema |
| `python3 -m cli backtest sync` | Same as backtest sync |

Full reference: `Trading-Journals/DailyCommands.md`

---

## Data universe

### Halal universe files

| File | Content |
|------|---------|
| `data/halal_universe/halal_master.json` | Full halal master with metadata per ticker |
| `data/halal_universe/halal_all_tickers.json` | Flat ticker list |
| `data/halal_universe/halal_sector_tickers.json` | Tickers grouped by GICS sector |

### Backtest input (primary)

| File | Content |
|------|---------|
| `data/input/master_data/halal_sector_full_universe.json` | ~1,223 tickers across 11 sectors — default full-universe backtest input |

Sectors: Communication Services, Consumer Discretionary, Consumer Staples, Energy, Financials, Health Care, Industrials, Information Technology, Materials, Real Estate, Utilities.

---

## Output paths

| Path | Content |
|------|---------|
| `data/output/trading_runs/unified_master_<date>/` | Daily unified backtest output |
| `data/output/trading_runs/unified_master_<date>/master_pilot.json` | Primary merged artifact |
| `data/output/backtest_registry/backtests.sqlite` | Dashboard registry index |
| `data/output/trading_runs/logs/` | Dashboard and job logs |

Per-sector staging dirs (`_staging_`) are ephemeral — deleted after merge when `--cleanup-staging` is set.

---

## Environment variables

| Variable | Purpose |
|----------|---------|
| `POLYGON_API_KEY` | OHLCV data (required for backtests) |
| `PHOENIX_POLYGON_ONLY=1` | Disable Yahoo fallback |
| `FMP_API_KEY` | Fundamentals, news, insider (full pipeline) |
| `FRED_API_KEY` | Macro agent |
| `OPENAI_API_KEY` | Geopolitics LLM (optional) |
| `SEC_EDGAR_USER_AGENT` | Insider SEC filings |
| `MTS_DASHBOARD_URL` | Override dashboard base URL for ingest links |

Copy from `.env.example` → `.env` on first setup.

---

## Daily workflow (typical)

```bash
cd MyTradingSpace
set -a && source .env && set +a

./bin/mts daily                    # run backtest
./bin/mts backtest sync            # ensure registry current
./bin/mts dashboard -b             # open UI

# Browse today's run:
# http://localhost:3055/research/backtests?run=data/output/trading_runs/unified_master_<date>/master_pilot.json
```

---

## Sprint feature map (reference)

Features shipped across Sprints 1–4:

| Sprint | Feature | Code |
|--------|---------|------|
| S-01 | Elder impulse + RS line | `agents/strategies/elder/` |
| S-02 | Darvas Box pattern | `agents/phoenix/patterns/darvas_box.py` |
| S-03 | Pocket Pivot pattern | `agents/phoenix/patterns/pocket_pivot.py` |
| S-05 | McClellan proxy | `agents/strategies/common/mcclellan.py` |
| S-06 | Stine strategy | `agents/strategies/stine/` |
| S-07 | TD Sequential | `agents/strategies/common/td_sequential.py` |
| S-08 | Buyable Gap-Up | `agents/phoenix/patterns/gap_up.py` |
| — | Recovery regime + upgrade | `recovery_regime.py`, `recovery_upgrade.py` |
| — | Entry pathways | `entry_pathways.py` |
| — | technical_recall profile | `backtest_signal.py` |
| — | Supplemental attach | `supplemental_patterns.py` |

Tests: `tests/test_sprint_patterns.py`, `tests/test_backtest_signal.py`
