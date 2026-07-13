# Requirements — Siraj Platform (2.0)

> **Code:** `apps/siraj-api/`, `apps/siraj-ui/`, job runner, backtest engine service

## Introduction

Siraj 2.0 is the UI-driven research platform for MyTradingSpace. All daily backtesting, registry exploration, and precision-focused confusion-matrix analysis MUST be initiated from the UI — not ad-hoc CLI.

## Requirements

### R-SJ-001 Backtest Lab as home

**Acceptance criteria:**
1. Default route `/` is Backtest Lab (registry + per-agent matrix + drilldown)
2. Today page shows market health only; defers precision metrics until labels mature
3. `/backtest` redirects to `/`

### R-SJ-002 UI job runner

**Acceptance criteria:**
1. Parallel universe backtest via `POST /api/v1/jobs/backtest/unified`
2. Sector backtest via `POST /api/v1/jobs/backtest/sector`
3. Daily ops via `POST /api/v1/jobs/daily` (includes backtest + desk)
4. Live progress: sector completion %, log tail, stop control
5. Registry sync after successful backtest

### R-SJ-003 Registry run explorer

**Acceptance criteria:**
1. `GET /api/v1/backtest/runs` lists runs with TP/FP/precision
2. `GET /api/v1/backtest/runs/{key}` returns per-agent confusion matrix
3. `GET /api/v1/backtest/runs/{key}/drilldown?agent=&bucket=` returns ticker rows

### R-SJ-004 Precision-first labeling

**Acceptance criteria:**
1. `GET /api/v1/backtest/labeling` reports labeled vs total tickers
2. Precision metrics hidden until ≥50% labels (eval window mature)
3. Phoenix score threshold slicing preserves existing `core/evaluation/` engines

### R-SJ-005 Resilience

**Acceptance criteria:**
1. Per-sector fault isolation via existing parallel pilot (no engine rewrite)
2. Partial progress surfaced in job API during long runs
3. Failed jobs retain logs for diagnosis

## Global constraints

- **GL-001:** No lookahead on signals (inherits backtest-evaluation)
- **GL-006:** Do not rewrite Phoenix/strategy engines — wrap existing pipelines
