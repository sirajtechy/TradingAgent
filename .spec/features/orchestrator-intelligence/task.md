# Tasks — Orchestrator & Intelligence

## Phase A — Scaffold (done)

- [x] `.spec/features/orchestrator-intelligence/` triplet _Requirements: R-ORCH-001–003, R-INT-001–003_

## Phase B — Verify baseline

- [ ] Import registry: all agents load _Requirements: R-ORCH-001_
- [ ] `./bin/mts loop ops --date YYYY-MM-DD` _Requirements: R-INT-003_
- [ ] `./bin/mts analyze --fusion full --ticker AAPL` smoke _Requirements: R-ORCH-002_

## Phase C — Retrofit legacy specs

- [ ] Map `docs/specs/PHOENIX_AGENT_SPEC.md` etc. → cross-links in requirement.md (no duplicate truth)
- [ ] EPIC-001 FEAT-002/003 loop items reference this spec folder
