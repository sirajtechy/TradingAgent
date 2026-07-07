# MyTradingSpace — Spec-Driven Development (STD)

> **Artifact chain:** `requirement.md` → `design.md` → `task.md`  
> Adapted from the TechnicalStockPrediction STD methodology, integrated with `.loop/` loop engineering.

## Purpose

This directory is the **engineering contract** for MyTradingSpace. It does not replace running code — it structures *how we build, verify, and autonomously operate* what already exists in `agents/`, `pipelines/`, and `apps/backtest-dashboard/`.

| Directory | Role |
|-----------|------|
| `.spec/steering/` | Persistent product, tech, and layout context for agents |
| `.spec/features/` | Per-engine R/D/T triplets (requirements, design, tasks) |
| `.spec/validation/` | V1–V4 validation suites + autonomous ops gates |
| `.spec/feature-map.yaml` | Links `FEAT-xxx` roadmap items → spec folders |
| `agents-knowledge-hub/` | Human-readable rule reference (links back here) |
| `.loop/` | Autonomous triage, plan, implement, verify loops |

## Workflow

### A — Specify (before coding)

1. Read `.spec/steering/` for context
2. Open `.spec/features/<engine>/requirement.md` — numbered **R** IDs
3. Read `design.md` — **P** properties, module map
4. Pick tasks from `task.md` — checkboxes with `_Requirements: Rn_`

### B — Implement (TDD, via loop)

1. `./bin/mts loop triage` → discover work
2. `./bin/mts loop select` → pick `auto_eligible` feature
3. `./bin/mts loop plan --feature FEAT-xxx` → plan pulls spec path from `feature-map.yaml`
4. Implement in isolated worktree (`loop/FEAT-xxx` branch)
5. Tag tests: `Validates: Rn` in docstrings

### C — Validate (deterministic)

1. `python -m pytest tests/ -q`
2. `python scripts/spec_validate.py` — spec artifacts present
3. Run V-suite from `.spec/validation/suites.md` (V1–V4)
4. `./bin/mts loop verify --feature FEAT-xxx`

### D — Operate autonomously (research ops)

1. `./bin/mts loop ops --date YYYY-MM-DD` — session agent health
2. `./bin/mts daily` — full-universe technical backtest
3. `./bin/mts backtest sync` — registry ingest
4. `./bin/mts dashboard -b` — Research Lab

See `.spec/features/autonomous-ops/` and `.spec/validation/autonomous-ops.md`.

## Feature index

| Feature folder | Engine | Code root |
|----------------|--------|-----------|
| [phoenix-engine](./features/phoenix-engine/) | Phoenix BUY/WATCH/AVOID, patterns | `agents/phoenix/` |
| [trader-strategies](./features/trader-strategies/) | Minervini → Stine (6 modules) | `agents/strategies/` |
| [technical-fusion](./features/technical-fusion/) | PASS gate, pathways, recovery | `agents/technical/` |
| [backtest-evaluation](./features/backtest-evaluation/) | Confusion matrix, profiles | `agents/orchestrator/backtest_phoenix.py` |
| [orchestrator-intelligence](./features/orchestrator-intelligence/) | FA, macro, news, full fusion | `agents/orchestrator/` |
| [autonomous-ops](./features/autonomous-ops/) | Daily loop, registry, dashboard | `pipelines/`, `./bin/mts` |

## ID conventions

| Prefix | Meaning | Example |
|--------|---------|---------|
| **R** | Requirement | R-PHX-001 hard filter 200 DMA |
| **P** | Correctness property | P-FUS-002 PASS gate consensus |
| **V** | Validation suite | V3 IT month sweep |
| **GL** | Global convention | GL-001 no lookahead |
| **FEAT** | Loop roadmap feature | FEAT-021 |

Full rule thresholds: [agents-knowledge-hub/phoenix-and-strategies.md](../agents-knowledge-hub/phoenix-and-strategies.md).

## Agent rule

**Before changing engine behavior:** update the relevant `.spec/features/*/requirement.md` (and design/task if structure changes).  
**After shipping:** mark task checkboxes, update `.loop/state/CURRENT.md`, run validation suite, update `.loop/state/feature-journal.md`.

**New session:** read `.loop/state/CURRENT.md` or prompt: *"Read CURRENT.md and continue the loop."*
