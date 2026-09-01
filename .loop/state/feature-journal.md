# Feature Journal

Loop-built feature history. Each run appends here — model context does not persist; this file does.

## Template entry

```md
## YYYY-MM-DD — FEAT-xxx
- Selected: ...
- Worktree: ...
- Plan: `.loop/state/plans/FEAT-xxx.md`
- Verify: pass/fail
- Reviewer: approve | reject
- Human merge: pending | merged
```
## 2026-06-10 19:17 UTC
Triage complete: 3 candidate(s). Top: FEAT-001.
## 2026-06-10 19:17 UTC
Selected `FEAT-001` — Config schema validator for env and data-source flags (score=2.8).
## 2026-06-10 19:17 UTC
Planner completed for `FEAT-001` → `.loop/state/plans/FEAT-001.md`.
## 2026-06-10 19:17 UTC
Triage complete: 3 candidate(s). Top: FEAT-001.
## 2026-06-10 19:18 UTC
Triage complete: 3 candidate(s). Top: FEAT-001.
## 2026-06-10 19:18 UTC
Triage complete: 2 candidate(s). Top: FEAT-002.
## 2026-06-10 19:18 UTC
Verify fail for `FEAT-001` — artifact `.loop/state/verify/FEAT-001.json`.
## 2026-06-10 19:18 UTC
Triage complete: 2 candidate(s). Top: FEAT-002.
## 2026-06-10 19:18 UTC
Triage complete: 2 candidate(s). Top: FEAT-002.
## 2026-06-10 19:18 UTC
Verify pass for `FEAT-001` — artifact `.loop/state/verify/FEAT-001.json`.
## 2026-06-10 19:18 UTC
FEAT-001 shipped: core/config_schema.py + ./bin/mts config validate + tests
## 2026-06-10 19:20 UTC
Triage complete: 1 candidate(s). Top: FEAT-003.
## 2026-06-10 19:21 UTC
Triage complete: 1 candidate(s). Top: FEAT-003.
## 2026-06-10 19:21 UTC
Triage complete: 1 candidate(s). Top: FEAT-003.
## 2026-06-10 19:21 UTC
Verify pass for `FEAT-002` — artifact `.loop/state/verify/FEAT-002.json`.
## 2026-06-10 19:21 UTC
Triage complete: 0 candidate(s). Top: none.
## 2026-06-10 19:22 UTC
Triage complete: 0 candidate(s). Top: none.
## 2026-06-10 19:22 UTC
Triage complete: 0 candidate(s). Top: none.
## 2026-06-10 19:22 UTC
Verify pass for `FEAT-003` — artifact `.loop/state/verify/FEAT-003.json`.
## 2026-06-11 18:49 UTC
Triage complete: 0 candidate(s). Top: none.
## 2026-06-11 18:49 UTC
Triage complete: 0 candidate(s). Top: none.
## 2026-06-11 18:52 UTC
Triage complete: 0 candidate(s). Top: none.
## 2026-06-11 18:52 UTC
Triage complete: 0 candidate(s). Top: none.
## 2026-06-11 18:52 UTC
Verify pass for `FEAT-007` — artifact `.loop/state/verify/FEAT-007.json`.
## 2026-06-11 18:53 UTC
Triage complete: 0 candidate(s). Top: none.
## 2026-06-12 14:06 UTC
Triage complete: 0 candidate(s). Top: none.
## 2026-06-13 13:30 UTC
Triage complete: 0 candidate(s). Top: none.
## 2026-06-13 13:30 UTC
Triage complete: 0 candidate(s). Top: none.
## 2026-09-01 — Trade simulation & expectancy layer (Devin, branch devin/*-trade-sim-expectancy)
Added `core/evaluation/trade_sim.py` + `expectancy.py`, `pipelines/trade_sim.py`, `./bin/mts pnl`, Research Lab `/research/pnl`.
Closes the "target-hit ≠ profit" gap: Phoenix BUY signals replayed with stop/T1/time exits, slippage, gaps, stop-first same-bar rule → expectancy R, PF, equity curve, drawdown, verdict gate (n≥30, ≥0.15R, PF≥1.25).
No Phoenix/fusion weight or hard-filter changes; no broker writes. Tests: tests/test_trade_sim*.py (29 offline).
