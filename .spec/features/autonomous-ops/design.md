# Design — Autonomous Ops

## Control plane

```
.loop/roadmap.yaml          ← feature queue
.spec/feature-map.yaml      ← FEAT → spec folder
scripts/loop_*.py           ← triage, select, plan, verify, ops
.bin/mts loop *             ← CLI wrapper
```

## Daily autonomous flow (target)

```
1. loop ops --date T-1        → intelligence cache OK?
2. mts daily --date T-1       → master_pilot.json
3. export eligible            → JSON + XLSX
4. mts backtest sync          → registry
5. mts dashboard -b           → operator review (human)
```

## Loop implement flow

```
triage → select (auto_eligible) → plan (reads .spec/features/*/task.md)
    → worktree branch loop/FEAT-xxx → implement → verify → human merge
```

## Module map

| Component | Path |
|-----------|------|
| CLI | `bin/mts`, `cli/` |
| Daily pipeline | `pipelines/daily.py` (or equivalent) |
| Loop scripts | `scripts/loop_triage.py`, `loop_select.py`, `loop_plan.py`, `loop_verify.py`, `loop_ops_run.py` |
| Spec validate | `scripts/spec_validate.py` |
| Policies | `.loop/policies/done-criteria.md` |
| Skills | `.loop/skills/spec-driven-development/SKILL.md` |

## Correctness properties

| ID | Property |
|----|----------|
| P-OPS-001 | verify fails if spec triplet missing for feature map |
| P-OPS-002 | ops check read-only (no side effects) |
| P-OPS-003 | daily command exit non-zero on catastrophic backtest failure |

## Cron / scheduling (operator)

Document in `Trading-Journals/DailyCommands.md` — not auto-installed by default.
