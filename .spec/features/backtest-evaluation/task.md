# Tasks — Backtest Evaluation

> Pilot feature for STD Phase B — primary validation anchor.

## Next (priority)

- [ ] V2 canary: 5-ticker master json smoke _Requirements: R-BT-001_

## Phase A — Scaffold (done)

- [x] `.spec/features/backtest-evaluation/` triplet _Requirements: R-BT-001–006_
- [x] `.spec/validation/suites.md` _Requirements: R-BT-006_

## Phase B — Pilot verification

- [ ] V1: `python -m pytest tests/ -q` _Requirements: R-BT-006_
- [ ] V2 canary: 5-ticker master json smoke _Requirements: R-BT-001_
- [x] V4 reference run: unified_master_2026-07-01 _Requirements: R-BT-001, R-BT-005_
- [x] Registry sync + dashboard load _Requirements: R-BT-004_
- [x] Document TP/FP=0 when eval window open _Requirements: R-BT-003_ (see knowledge hub + dashboard)

## Phase C — Retrofit

- [ ] Map BT-* IDs to knowledge hub backtesting-and-evaluation.md
- [ ] Automate V3 monthly sweep in `./bin/mts loop ops` or cron doc

## Commands (reference)

```bash
python3 scripts/backtests/run_master_data_parallel_pilot.py \
  --signal-date 2026-07-01 \
  --master-json data/input/master_data/halal_sector_full_universe.json \
  --merged-output data/output/trading_runs/unified_master_2026-07-01/master_pilot.json \
  --backtest-signal-profile technical_recall \
  --sector-jobs 11 --workers 8 --period-workers 2 --cleanup-staging

./bin/mts backtest sync
python3 scripts/dashboard/export_eligible_backtest.py --run data/output/trading_runs/unified_master_2026-07-01/master_pilot.json
```
