# Requirements — Phoenix Engine

> **Code:** `agents/phoenix/`  
> **Knowledge hub:** [phoenix-and-strategies.md](../../agents-knowledge-hub/phoenix-and-strategies.md) (PX-001–PX-010)

## Introduction

Phoenix is the primary technical scoring engine: hard filters, Stage 2 trend template, pattern detection, and BUY/WATCH/AVOID classification. All logic is evaluated at `signal_date` with no lookahead.

## Requirements

### R-PHX-001 Hard filters (mandatory)

**User story:** As an operator, I want tickers failing trend/liquidity gates excluded before scoring.

**Acceptance criteria:**
1. WHEN price ≤ 200 DMA THEN classification SHALL be AVOID (hard filter)
2. WHEN price ≤ 50 DMA THEN classification SHALL be AVOID
3. WHEN price ≤ 150 DMA THEN classification SHALL be AVOID
4. WHEN volume < 100k shares/day (20d avg) THEN AVOID
5. WHEN price < $5 THEN AVOID
6. Hard filter failure SHALL set `hard_filter_passed = false`

### R-PHX-002 Stage 2 trend template

**User story:** As a trend trader, I want Weinstein Stage 2 confirmation before bullish Phoenix.

**Acceptance criteria:**
1. Stage 2 requires price > 150 DMA > 200 DMA with rising 200 DMA
2. Stage 2 failure SHALL cap classification at WATCH (not BUY)
3. `stage2_passed` SHALL be exposed in output JSON

### R-PHX-003 Pattern detection (no lookahead)

**User story:** As a researcher, I want pattern flags computed only from bars ≤ signal_date.

**Acceptance criteria:**
1. Patterns include: VCP, Darvas box, pocket pivot, BGU, TD Sequential, etc. per knowledge hub
2. Each pattern SHALL have `detected: bool` and metadata at signal date
3. Pattern scan SHALL NOT use future bars

### R-PHX-004 Phoenix score and classification

**User story:** As an operator, I want a 0–100 score with BUY/WATCH/AVOID labels.

**Acceptance criteria:**
1. Score components: trend, momentum, volume, pattern bonus per design weights
2. BUY when score ≥ threshold AND hard filters pass AND Stage 2 pass
3. WATCH when score in middle band or Stage 2 fail with decent score
4. AVOID otherwise or on hard filter fail

### R-PHX-005 LangGraph pipeline

**User story:** As a developer, I want a deterministic graph: fetch → indicators → patterns → score.

**Acceptance criteria:**
1. Graph nodes SHALL be invokable with `ticker`, `signal_date`
2. Output SHALL match `PhoenixResult` schema used by orchestrator
3. Polygon-only mode supported via `PHOENIX_POLYGON_ONLY=1`

### R-PHX-006 Backtest integration

**User story:** As a backtester, I want Phoenix results embedded in `master_pilot.json`.

**Acceptance criteria:**
1. Orchestrator SHALL call Phoenix per ticker/sector job
2. Phoenix block SHALL include score, classification, patterns, hard_filter_passed
3. Failures SHALL be logged without aborting full universe run

## Global constraints (GL)

- **GL-001:** No indicator or pattern may use OHLCV after `signal_date`
- **GL-002:** All thresholds documented in knowledge hub remain source for numeric values
