# Legacy agent specs

Per-agent design notes written before STD adoption. **Do not duplicate business logic here.**

## Source of truth (current)

| Need | Read |
|------|------|
| Requirements + tasks | [.spec/features/](../.spec/features/) |
| Rule thresholds (shareable) | [agents-knowledge-hub/phoenix-and-strategies.md](../agents-knowledge-hub/phoenix-and-strategies.md) |
| Agent template (new agents) | [AGENT_TEMPLATE.md](./AGENT_TEMPLATE.md) |

## Legacy files (reference only)

- `PHOENIX_AGENT_SPEC.md` → `.spec/features/phoenix-engine/`
- `ORCHESTRATOR_*.md` → `.spec/features/orchestrator-intelligence/`
- `*_AGENT_SPEC.md` (macro, news, etc.) → orchestrator-intelligence + intelligence-agents hub doc
- `PIPELINES.md`, `FREE_DATA_SOURCES.md` → `.spec/steering/tech.md`, autonomous-ops

When updating behavior, change `.spec/features/*/requirement.md` first, then code, then knowledge hub.
