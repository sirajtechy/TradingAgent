# Design — Backtest Evaluation

## Architecture

```
halal_sector_full_universe.json
    → sector job split (11 sectors)
    → worker pool: Phoenix + 6 strategies + fusion per ticker
    → merge master_pilot.json
    → forward label pass
    → optional export eligible / technical_pass
    → backtest sync → registry.sqlite
    → dashboard Research Lab
```

## Key scripts

| Script | Role |
|--------|------|
| `run_master_data_parallel_pilot.py` | Main universe runner |
| `export_eligible_backtest.py` | Dashboard export |
| `scripts/backtests/*` | Supporting utilities |

## Registry schema (conceptual)

- Run metadata: signal_date, profile, path, counts
- Per-ticker rows for dashboard queries

## Correctness properties

| ID | Property |
|----|----------|
| P-BT-001 | Ticker count in output ≤ universe count |
| P-BT-002 | Every ticker has signal_date in metadata |
| P-BT-003 | Re-sync same file does not corrupt registry |
| P-BT-004 | Metrics zero when eval window open (not a bug) |

## Performance targets

- Full universe ~7 min with `--sector-jobs 11 --workers 8 --period-workers 2`
- Staging cleanup via `--cleanup-staging`

## Testing strategy

- Unit: labeling math, export filters
- V2/V3/V4 per validation suites
- Dashboard API smoke test
