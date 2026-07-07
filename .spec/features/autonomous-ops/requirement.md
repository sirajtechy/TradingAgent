# Requirements — Autonomous Ops

> **Code:** `pipelines/`, `./bin/mts`, `scripts/loop_*.py`, `.loop/`

## Introduction

Autonomous ops makes existing engines run without manual glue: daily backtest, registry sync, dashboard, loop triage/plan/verify, and research session health checks.

## Requirements

### R-OPS-001 Daily pipeline

**Acceptance criteria:**
1. `./bin/mts daily` runs full-universe backtest for configured date
2. Uses halal master universe and default or configured profile
3. Writes artifacts under `data/output/trading_runs/`

### R-OPS-002 Backtest registry sync

**Acceptance criteria:**
1. `./bin/mts backtest sync` ingests latest runs
2. Idempotent for unchanged files
3. Dashboard lists synced runs

### R-OPS-003 Dashboard serve

**Acceptance criteria:**
1. `./bin/mts dashboard -b` builds/serves Research Lab on port 3055
2. Backtest, Phoenix, eligible routes functional

### R-OPS-004 Loop engineering

**Acceptance criteria:**
1. `./bin/mts loop triage|select|plan|verify` operational
2. Plan pulls spec from `.spec/feature-map.yaml`
3. Verify includes spec artifact check + pytest

### R-OPS-005 Research ops health

**Acceptance criteria:**
1. `./bin/mts loop ops --date DATE` checks context cache
2. Reports macro, market_summary, geopolitics status
3. Journals to ops journal path

### R-OPS-006 STD gate on done

**Acceptance criteria:**
1. Feature done requires spec triplet exists for mapped folder
2. `scripts/spec_validate.py` passes
3. `.loop/policies/done-criteria.md` references `.spec/`

### R-OPS-007 Human boundaries

**Acceptance criteria:**
1. Loop MUST NOT auto-merge to main
2. Loop MUST NOT place broker orders
3. Documented in AGENTS.md and product steering

## Global constraints

- **GL-007:** Autonomous = unattended artifact production, not unapproved production deploy
