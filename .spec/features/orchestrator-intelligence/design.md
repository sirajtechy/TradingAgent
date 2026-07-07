# Design — Orchestrator & Intelligence

## Architecture

```
CLI / pipelines
    → orchestrator/router
        → phoenix backtest path
        → analyze fusion path
        → intelligence session path
    → context cache JSON
    → optional LLM enrichment (OpenAI)
```

## Module map

| Area | Path |
|------|------|
| Backtest orchestrator | `agents/orchestrator/backtest_phoenix.py` |
| Fusion router | `agents/orchestrator/` (analyze entry) |
| Intelligence | `agents/intelligence/` |
| FA | `agents/fa/` |
| Registry | `agents/_registry.py` |

## Correctness properties

| ID | Property |
|----|----------|
| P-ORCH-001 | Registry enumerate == documented agent count |
| P-ORCH-002 | Backtest merge preserves ticker key uniqueness |
| P-INT-001 | Ops check passes iff 3/3 session agents in cache |

## Testing strategy

- Registry import smoke test
- `loop_ops_run.py` health check (read-only)
- Analyze fusion manual smoke on one ticker
