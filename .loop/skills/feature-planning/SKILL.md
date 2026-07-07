---
name: feature-planning
description: Turn a selected MyTradingSpace feature into a bounded implementation plan with file scope, acceptance criteria, tests, and rollback notes. Use before any loop implementer runs.
---

# Feature Planning Skill

## Goals

- Produce a bounded implementation plan in `.loop/state/plans/<FEAT-ID>.md`
- Pull spec context from `.spec/features/<engine>/` via `feature-map.yaml`
- Keep blast radius small
- Require explicit acceptance criteria from `roadmap.yaml`
- List tests before coding begins

## Output format

0. Spec paths (requirement, design, task) — auto-injected by `loop_plan.py`
1. Feature summary
2. Acceptance criteria (copy from roadmap + expand from `.spec/features/*/requirement.md`)
3. File impact map
4. Test plan (reference V-suite level from `.spec/validation/suites.md`)
5. Risks and assumptions
6. Done checklist (from `.loop/policies/done-criteria.md`)

## Rules

- Read `.loop/skills/spec-driven-development/SKILL.md` first
- Do not start coding in the planner step
- Do not expand scope beyond the feature card
- Escalate ambiguous features to human triage
- Prefer additive changes over invasive refactors
