# Tasks — Autonomous Ops

> **Primary goal:** all engines run autonomously with human review at the end.

## Next (priority)

- [ ] Run end-to-end: ops → daily → sync → export → dashboard _Requirements: R-OPS-001–003_

## Phase A — Scaffold (done)

- [x] `.spec/` tree + steering + feature-map.yaml _Requirements: R-OPS-006_
- [x] `.spec/features/autonomous-ops/` triplet _Requirements: R-OPS-001–007_
- [x] Loop skill spec-driven-development _Requirements: R-OPS-004_
- [x] Update AGENTS.md, done-criteria, roadmap EPIC-005 _Requirements: R-OPS-004, R-OPS-006_

## Phase B — Wire loop to spec (done)

- [x] `loop_common.get_spec_dir_for_feature()` _Requirements: R-OPS-004_
- [x] `loop_plan.py` embeds spec paths in plan _Requirements: R-OPS-004_
- [x] `loop_verify.py` runs spec_validate _Requirements: R-OPS-006_
- [x] `scripts/spec_validate.py` _Requirements: R-OPS-006_

## Phase C — Autonomous daily (operator enablement)

- [x] Document one-liner daily cron in DailyCommands.md _Requirements: R-OPS-001_
- [ ] Run end-to-end: ops → daily → sync → export → dashboard _Requirements: R-OPS-001–003_
- [x] `scripts/autonomous_daily.sh` wrapper _Requirements: R-OPS-001_

## Verification checklist (done)

- [x] `python scripts/spec_validate.py` → exit 0
- [x] `./bin/mts loop triage` → runs (backlog empty when all FEAT items done)
- [x] `./bin/mts loop plan --feature FEAT-019` → cites `.spec/features/backtest-evaluation/`
- [x] `./bin/mts loop verify --feature FEAT-020` → spec check passes
