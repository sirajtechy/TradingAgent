# Tasks — Trader Strategies

> FEAT-012–017 baseline **shipped** (all six modules + pathways).

## Phase A — Scaffold (done)

- [x] `.spec/features/trader-strategies/` triplet _Requirements: R-STR-001–008_
- [x] Knowledge hub trader-strategies.md _Requirements: GL-002_

## Phase B — Verify baseline

- [ ] `pytest tests/ -k "strateg or stine or elder or moglen" -q` _Requirements: R-STR-002–007_
- [ ] Backtest one date; verify strategy counts in master_pilot _Requirements: R-STR-008_
- [ ] Dashboard shows Stine/Elder/Breitstein columns _Requirements: R-STR-008_

## Phase C — Rule retrofit

- [ ] When changing STR-* rules, update requirement R-IDs + knowledge hub
- [ ] Add Validates docstring on new/changed tests
- [ ] Re-run V3 month sweep _Requirements: P-STR-003_

## EPIC-004 (shipped via FEAT-012–017)

- [x] FEAT-012 Strategy signal contract and registry
- [x] FEAT-013 Minervini module
- [x] FEAT-014 Moglen module
- [x] FEAT-015 McIntosh module
- [x] FEAT-016 Breitstein module
- [x] FEAT-017 Strategy blend + analyze CLI
