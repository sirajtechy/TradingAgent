# Tasks — Technical Fusion

## Phase A — Scaffold (done)

- [x] `.spec/features/technical-fusion/` triplet _Requirements: R-FUS-001–006_

## Phase B — Verify baseline

- [ ] `pytest tests/ -k "fusion or pathway or recovery or technical" -q` _Requirements: R-FUS-001–004_
- [ ] Run master backtest with `--backtest-signal-profile technical_recall` _Requirements: R-FUS-005, R-FUS-006_
- [ ] Export eligible + technical_pass for same run _Requirements: R-FUS-002_

## Phase C — Rule retrofit

- [ ] Sync FUS-* changes to requirement.md + knowledge hub
- [ ] Compare PASS count strict vs recall on benchmark date _Requirements: P-FUS-001_
