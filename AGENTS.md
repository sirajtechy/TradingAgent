# MyTradingSpace — Agent instructions

This repository uses **spec-driven development (STD)** plus **loop engineering** ([Addy Osmani](https://addyosmani.com/blog/loop-engineering/)): specify requirements in `.spec/`, discover work via loop, execute in isolation, verify with checkers, persist state on disk.

## Before any coding session

1. Read `.spec/README.md` and `.loop/state/CURRENT.md` (active work pointer)
2. Read `.loop/policies/done-criteria.md` and `.loop/policies/risk-guardrails.md`
3. Open the feature triplet: `.spec/features/<engine>/{requirement,design,task}.md`
4. Check `.loop/state/queue.json` for selected work (refresh: `./bin/mts loop triage`)
5. Skills: `.loop/skills/spec-driven-development/`, feature-planning, trading-architecture, testing-standards
6. Operator journals: `Trading-Journals/DailyCommands.md`
7. Cursor rules: `.cursor/rules/mts-session-bootstrap.mdc` (auto-loaded)

## Three layers

| Layer | Purpose | Entry |
|-------|---------|--------|
| **STD (`.spec/`)** | R/D/T requirements, validation V1–V4 | `.spec/features/<engine>/` |
| **Feature loop** | Build code in worktrees | `./bin/mts loop triage` → `select` → `plan` → `verify` |
| **Research ops** | Daily backtest + intelligence health | `./bin/mts loop ops`, `./scripts/autonomous_daily.sh` |

## Human boundaries (never automate)

- Merge to `main`
- Live trading / broker writes
- Phoenix or fusion **weight** changes without backtest + quant-risk review
- Final buy/hold/avoid decision (use `agent_breakdown` from `--fusion full`)

## Architecture

- **Spec contract:** `.spec/` (engineering) + `agents-knowledge-hub/` (human rule reference)
- **Agents:** `agents/`
- **Orchestrator:** `agents/orchestrator/`
- **CLI:** `./bin/mts`
- **Loop control plane:** `.loop/`
- **Legacy per-agent specs:** `docs/specs/` → cross-link to `.spec/features/`

## Sub-agents (roles)

| Agent | Role |
|-------|------|
| Triage | Discover and rank work |
| Planner | Plan from roadmap + `.spec/` — no code |
| Implementer | Code in worktree only |
| Reviewer | Adversarial checker |
| Quant-risk | Block scoring/execution semantic changes |
| Test | pytest + V-suite + spec_validate |
| Docs | README, journals, spec task checkboxes |

## Verify before marking done

```bash
python scripts/spec_validate.py
python -m pytest tests/ -q
./bin/mts loop verify --feature FEAT-xxx
```

## Autonomous daily (engines without manual glue)

```bash
./scripts/autonomous_daily.sh              # yesterday
./scripts/autonomous_daily.sh 2026-07-01   # explicit date
./bin/mts dashboard -b                     # human review
```

**New session one-liner:** `Read CURRENT.md and continue the loop.`

See `.spec/validation/autonomous-ops.md` and `.spec/features/autonomous-ops/`.
