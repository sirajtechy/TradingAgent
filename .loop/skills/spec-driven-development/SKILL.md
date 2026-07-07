---
name: spec-driven-development
description: Follow MyTradingSpace STD workflow — read .spec steering and feature triplets, tag tests with Validates R-IDs, run spec_validate and V-suites before done. Use for any engine or loop feature work.
---

# Spec-Driven Development Skill

## When to use

- Before changing Phoenix, strategies, fusion, backtest, orchestrator, or ops
- When `./bin/mts loop plan` or `verify` runs
- When retrofitting rules from `agents-knowledge-hub/`

## Workflow

1. **Steering:** `.spec/steering/product.md`, `tech.md`, `structure.md`
2. **Feature triplet:** `.spec/features/<engine>/requirement.md` → `design.md` → `task.md`
3. **Map:** `.spec/feature-map.yaml` resolves `FEAT-xxx` → folder
4. **Implement:** code only after task checkbox selected; no logic removal
5. **Test:** `Validates: R-xxx` in docstrings; run V-suite per `.spec/validation/suites.md`
6. **Validate:** `python scripts/spec_validate.py` + `./bin/mts loop verify --feature FEAT-xxx`
7. **Update:** check task.md boxes; sync knowledge hub if thresholds change

## ID rules

| Prefix | File |
|--------|------|
| R-* | requirement.md |
| P-* | design.md |
| Tasks | task.md `_Requirements: Rn_` |

Full numeric thresholds: `agents-knowledge-hub/phoenix-and-strategies.md` (not duplicated in .spec unless R-ID changes).

## Do not

- Skip requirement update when changing business rules
- Merge without human review
- Use forward bars for signals (GL-001)

## Autonomous ops

Daily path: `scripts/autonomous_daily.sh` — gates in `.spec/validation/autonomous-ops.md`
