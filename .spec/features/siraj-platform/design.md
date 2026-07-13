# Design — Siraj Platform (2.0)

## Architecture

```
siraj-ui (React :5173)
    ↓ REST
siraj-api (FastAPI :8000)
    ├── services/backtest_engine.py  → registry + drilldown
    ├── services/confusion_lab.py    → master_pilot precision slices
    ├── jobs/runner.py               → wraps parallel pilot + mts sync
    └── services/progress_parser.py  → sector progress from logs
            ↓
core/persistence/backtest_store.py
scripts/backtests/run_master_data_parallel_pilot.py
```

## Job workflows

| workflow_id | UI trigger | Backend |
|-------------|-----------|---------|
| `parallel_backtest` | Run from UI | parallel pilot → registry sync |
| `sector_backtest` | Sector mode | `mts sector` → registry sync |
| `daily_ops_full` | Ops page | spec_validate → backtest → chief → desk |

## Progress model

Log lines parsed:
- `Running N sector pilots` → total_sectors
- `done: SectorName` → sectors_done list + pct bar
- `Tickers: N` → merge complete

## Confusion drilldown

Port of v1 `confusionBucket.ts` logic in Python (`backtest_engine._bucket_for_row`). Agents: phoenix, minervini, moglen, breitstein, mcintosh, technical, fusion.

## IA change

- `/` Backtest Lab (product core)
- `/today` summary only (no misleading precision on immature labels)
- v1 `apps/backtest-dashboard/` deprecated; not linked from nav
