# Validation suites — MyTradingSpace

Mapped from TechnicalStockPrediction V1–V4 to trading engine reality.

## Suite overview

| Suite | Name | Scope | Requirement anchor |
|-------|------|-------|-------------------|
| **V1** | Unit | `pytest tests/ -q` | R-BT-006, all P-* unit properties |
| **V2** | Canary | ~5 tickers, 1 signal_date | R-BT-001, R-PHX-006 |
| **V3** | IT sweep | ~50 tickers × 20 trading days | R-BT-002, R-STR-008 |
| **V4** | Full universe | ~1223 tickers, 1 date | R-BT-001, R-OPS-001, GL-005 |

## V1 — Unit

```bash
cd MyTradingSpace
python -m pytest tests/ -q
```

**Pass criteria:** exit 0, no skipped critical phoenix/fusion tests.

## V2 — Canary backtest

Create or use `data/input/master_data/canary_5.json` (or subset flag if supported).

```bash
python3 scripts/backtests/run_master_data_parallel_pilot.py \
  --signal-date 2026-07-01 \
  --master-json data/input/master_data/canary_5.json \
  --merged-output data/output/trading_runs/canary_v2/master_pilot.json \
  --backtest-signal-profile technical_recall \
  --sector-jobs 2 --workers 2 --period-workers 1 --cleanup-staging
```

**Pass criteria:** master_pilot.json exists, ≥1 ticker with phoenix block, no worker crash.

## V3 — IT month sweep

Run V2-style backtest for ~20 signal dates on ~50 ticker subset (script or loop).

**Pass criteria:** labeling consistent; strategy counts non-null; runtime bounded.

## V4 — Full universe

```bash
python3 scripts/backtests/run_master_data_parallel_pilot.py \
  --signal-date 2026-07-01 \
  --master-json data/input/master_data/halal_sector_full_universe.json \
  --merged-output data/output/trading_runs/unified_master_2026-07-01/master_pilot.json \
  --backtest-signal-profile technical_recall \
  --sector-jobs 11 --workers 8 --period-workers 2 --cleanup-staging
```

**Pass criteria:** ~504+ eligible typical; completes <15 min; sync + dashboard load.

## When to run

| Trigger | Suites |
|---------|--------|
| Every loop verify | V1 + spec_validate |
| Phoenix/strategy rule change | V1, V2, V3 |
| Pre-merge feature branch | V1, V2 |
| Weekly ops | V4 + registry sync |
| Autonomous daily | V4 (production path) + export |

## spec_validate

```bash
python scripts/spec_validate.py
```

Ensures all mapped features have requirement.md, design.md, task.md and steering files exist.

See also [autonomous-ops.md](./autonomous-ops.md).
