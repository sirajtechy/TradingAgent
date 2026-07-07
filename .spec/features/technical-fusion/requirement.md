# Requirements — Technical Fusion

> **Code:** `agents/technical/`  
> **Knowledge hub:** technical-fusion-and-entry-pathways.md, FUS-* IDs

## Introduction

Technical fusion combines Phoenix output, recovery regime, entry pathways, and enrichment profiles into PASS/FAIL gates and unified technical signals for live vs backtest modes.

## Requirements

### R-FUS-001 Unified technical agent

**Acceptance criteria:**
1. Single entrypoint produces technical bundle for ticker + signal_date
2. Bundle includes Phoenix summary, pathways, recovery flags
3. Callable from orchestrator and `./bin/mts analyze`

### R-FUS-002 PASS enrichment gate (live)

**Acceptance criteria:**
1. `enrichment_strict` profile requires consensus rules per FUS-002
2. PASS tickers SHALL be exportable as `technical_pass.json`
3. FAIL SHALL include explicit reason codes

### R-FUS-003 Entry pathways

**Acceptance criteria:**
1. Pathways: trend_continuation, recovery, elder_impulse, etc. per hub
2. Multiple pathways MAY be true; primary pathway selected for display
3. Pathway logic uses only signal_date data

### R-FUS-004 Recovery regime

**Acceptance criteria:**
1. Recovery detection augments WATCH/BUY eligibility in recovery profile
2. McClellan/market context MAY enhance recovery (via mcintosh)
3. Configurable via backtest signal profile

### R-FUS-005 Backtest signal profiles

**Acceptance criteria:**
1. Profiles include: `technical_recall`, `enrichment_strict`, others in registry
2. Profile selects which gates apply for labeling and export
3. CLI `--backtest-signal-profile` passed through master backtest script

### R-FUS-006 Technical recall (research)

**Acceptance criteria:**
1. `technical_recall` maximizes stack recall for confusion matrix research
2. SHALL NOT be used as sole live trading gate without strict profile

## Global constraints

- **GL-001:** No lookahead
- **GL-004:** Profile name MUST be explicit in run metadata
