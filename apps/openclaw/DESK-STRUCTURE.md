# OpenClaw Desk Structure

Four OpenClaw agents map to **one orchestrator + three analysis desks**. Each desk owns its skills folder so new capabilities plug in without touching Chief.

## Agents

| OpenClaw ID | Display name | Flavor | Workspace | Skills today |
|-------------|--------------|--------|-----------|--------------|
| `chief-of-staff` | Chief of Staff | Orchestrator | `openclaw/workspace/` | `trading-orchestrator`, `buy-brief`, `ops-loop`, `daily-unified-pilot`, `sector-pilot` |
| `technical-desk` | Technical Desk | Technical | `openclaw/workspaces/technical-desk/` | `phoenix-only`, `technical-only` |
| `fundamental-desk` | Fundamental Desk | Fundamental | `openclaw/workspaces/fundamental-desk/` | `fundamental-only` |
| `context-desk` | Context Desk | Sentiment & context | `openclaw/workspaces/context-desk/` | `full-intelligence`, `intelligence-context`, `registry-agent` |

## Python registry → desk

| Desk | Registry agents |
|------|-----------------|
| **Technical** | `phoenix`, `technical` (+ Minervini, Moglen, Breitstein, McIntosh, Elder, Stine inside unified TA) |
| **Fundamental** | `fundamental` |
| **Context** | `macro`, `market_summary`, `news`, `insider`, `sentiment`, `geopolitics` |

Chief fuses desks via CLI fusion modes (`phoenix-fa`, `full`, etc.) — see `docs/specs/ORCHESTRATOR_MODES.md`.

## Adding a new skill

1. Pick the desk (or Chief for pipelines/ops only).
2. Create `openclaw/workspaces/<desk>/skills/<skill-name>/SKILL.md` (or `openclaw/workspace/skills/` for Chief).
3. Add `"<skill-name>"` to that agent's `skills` array in `~/.openclaw/openclaw.json`.
4. Document routing in that desk's `AGENTS.md`.
5. `openclaw gateway restart` and `openclaw skills list`.

### Planned skill slots (examples)

| Desk | Future skills |
|------|----------------|
| Technical | `minervini-only`, `moglen-only`, `sector-technical-scan` |
| Fundamental | `fmp-fundamental`, `shariah-screen` |
| Context | `macro-only`, `news-only`, `insider-only`, `sentiment-only`, `geopolitics-only` |
| Chief | `morning-brief`, `portfolio-review` |

## Mobile / UI

Default agent: **Chief of Staff** (`chief-of-staff`). Switch to a desk agent for deep single-flavor work.

Legacy agent IDs (`trading-orchestrator`, `phoenix-analyst`, …) were replaced — re-select default agent in OpenClaw mobile if needed.
