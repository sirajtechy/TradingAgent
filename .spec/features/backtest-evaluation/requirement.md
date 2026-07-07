# Requirements — Backtest Evaluation

> **Code:** `agents/orchestrator/backtest_phoenix.py`, `scripts/backtests/`, registry, dashboard APIs

## Introduction

Backtest evaluation runs the full universe in parallel, labels forward target hits, computes confusion-matrix metrics, and ingests results into the Research Lab registry.

## Requirements

### R-BT-001 Master parallel backtest

**Acceptance criteria:**
1. Script: `scripts/backtests/run_master_data_parallel_pilot.py`
2. Inputs: `--signal-date`, `--master-json`, `--merged-output`, sector/worker counts
3. Output: `master_pilot.json` with per-ticker Phoenix + strategies + fusion

### R-BT-002 Forward labeling

**Acceptance criteria:**
1. Target hit evaluated over `eval_days` (default 15) forward from signal_date
2. Labels: TP, FP, TN, FN for configured signal definition
3. No forward prices used for signal generation (GL-001)

### R-BT-003 Confusion matrix metrics

**Acceptance criteria:**
1. Run summary includes precision, recall, F1 where eval window complete
2. Zero metrics when forward window incomplete (expected, documented)
3. Dashboard displays matrix from registry

### R-BT-004 Registry ingest

**Acceptance criteria:**
1. `./bin/mts backtest sync` ingests master_pilot into SQLite registry
2. Dashboard resolves run by relative path query param
3. Duplicate sync is idempotent or versioned

### R-BT-005 Eligible export

**Acceptance criteria:**
1. `scripts/dashboard/export_eligible_backtest.py` produces JSON + XLSX
2. Filters align with active signal profile
3. API route `/api/research/backtests/eligible` serves export

### R-BT-006 Validation suites V1–V4

**Acceptance criteria:**
1. V1: unit pytest
2. V2: canary (~5 tickers)
3. V3: IT month sweep subset
4. V4: full universe ~1223 tickers
5. Documented in `.spec/validation/suites.md`

## Global constraints

- **GL-001:** No lookahead on signals
- **GL-005:** Full universe run MUST complete without manual intervention (autonomous ops)
