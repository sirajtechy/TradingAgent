# Requirements — Trader Strategies

> **Code:** `agents/strategies/`  
> **Knowledge hub:** STR-EL-001–STR-ST-003, trader-strategies.md

## Introduction

Six independent trader modules produce `StrategySignal` overlays on Phoenix/technical output: Minervini, Moglen, Breitstein, McIntosh, Elder, Stine. Each module is registered and invoked by the orchestrator during backtest and analyze flows.

## Requirements

### R-STR-001 Module registry

**Acceptance criteria:**
1. Each strategy SHALL have stable ID: minervini, moglen, breitstein, mcintosh, elder, stine
2. Registry SHALL expose `run(ticker, signal_date, context) -> StrategySignal`
3. Missing data SHALL return neutral signal with reason, not exception

### R-STR-002 Minervini (S-01)

**Acceptance criteria:**
1. VCP / trend template alignment per knowledge hub STR-MN-*
2. Signal: bullish | neutral | bearish with confidence
3. No lookahead on volume/price checks

### R-STR-003 Moglen (S-02 Darvas + S-03 Pocket Pivot)

**Acceptance criteria:**
1. Darvas box breakout detection at signal_date
2. Pocket pivot volume/price rules
3. Combined signal reflects stronger of aligned sub-rules

### R-STR-004 Breitstein (S-04)

**Acceptance criteria:**
1. CANSLIM-style fundamental proxy where data available
2. Technical alignment with Phoenix trend state

### R-STR-005 McIntosh (S-05 McClellan proxy)

**Acceptance criteria:**
1. Market breadth proxy from sector/index context
2. Recovery regime enhancement when configured

### R-STR-006 Elder (S-06)

**Acceptance criteria:**
1. Triple screen / impulse rules per STR-EL-*
2. Elder bullish SHALL appear in backtest strategy counts

### R-STR-007 Stine (S-07 TD Sequential + S-08 BGU)

**Acceptance criteria:**
1. TD Sequential setup/countdown at signal_date
2. BGU (bullish gap up) pattern flag
3. Stine module integrated in parallel backtest workers

### R-STR-008 Orchestrator aggregation

**Acceptance criteria:**
1. All six modules run per ticker in master backtest
2. Results stored under `strategies: { id: StrategySignal }` in master_pilot
3. Sector parallel jobs preserve strategy outputs

## Global constraints

- **GL-001:** No lookahead
- **GL-003:** Strategy modules MUST NOT mutate Phoenix internal state
