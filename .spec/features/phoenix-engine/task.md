# Tasks — Phoenix Engine

> Baseline implementation **shipped**. Use this checklist for changes and regression proof.

## Phase A — Scaffold (done)

- [x] Create `.spec/features/phoenix-engine/` triplet _Requirements: R-PHX-001–006_
- [x] Link knowledge hub PX rules _Requirements: GL-002_

## Phase B — Verify baseline (maintenance)

- [ ] Run V1 unit: `pytest tests/ -k phoenix -q` _Requirements: R-PHX-003, R-PHX-004_
- [ ] Run V2 canary backtest (5 tickers) _Requirements: R-PHX-006_
- [ ] Confirm hard filter blocks BUY on fixture _Requirements: R-PHX-001, P-PHX-002_

## Phase C — Rule retrofit (when changing thresholds)

- [ ] Update R-IDs in requirement.md if rule changes _Requirements: GL-002_
- [ ] Update `agents-knowledge-hub/phoenix-and-strategies.md` in sync
- [ ] Add/adjust test with `Validates: R-PHX-xxx` docstring
- [ ] Re-run full universe backtest for one signal_date _Requirements: R-PHX-006_

## Future enhancements (optional)

- [ ] Extract pattern registry table from knowledge hub into typed config
- [ ] Integration test: graph end-to-end with mocked Polygon
