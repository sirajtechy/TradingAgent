# Structure steering — MyTradingSpace

## Repository layout

```
MyTradingSpace/
├── .spec/                    # STD artifacts (this tree)
├── .loop/                    # Loop engineering control plane
├── agents/                   # All agents
│   ├── phoenix/              # Pattern + score engine
│   ├── technical/            # Unified TA + fusion
│   ├── strategies/           # Six trader modules
│   ├── orchestrator/         # Backtest + full pipeline
│   └── _registry.py          # AgentSpec registry
├── agents-knowledge-hub/     # Human rule reference
├── apps/backtest-dashboard/  # Research Lab UI
├── pipelines/                # daily, analyze, backtest
├── scripts/                  # backtests, loop, dashboard export
├── tests/                    # pytest
├── data/                     # universe, output, registry
└── Trading-Journals/         # DailyCommands.md
```

## Layer responsibilities

| Layer | Owns | Must not |
|-------|------|----------|
| `agents/phoenix/` | Hard filters, patterns, score | Strategy fusion logic |
| `agents/strategies/` | Trader modules, StrategySignal | Phoenix graph internals |
| `agents/technical/` | Fusion, pathways, backtest profiles | FA/intelligence |
| `agents/orchestrator/` | Multi-agent backtest, labeling | Individual pattern rules |
| `pipelines/` | CLI entrypoints, daily automation | Low-level indicator math |
| `.spec/features/` | Requirements & traceability | Executable code |

## Naming

- Strategy IDs: `minervini`, `moglen`, `breitstein`, `mcintosh`, `elder`, `stine`
- Spec folders: kebab-case (`phoenix-engine`, `trader-strategies`)
- Loop features: `FEAT-xxx` in `roadmap.yaml`

## Extension pattern (new agent)

1. `.spec/features/orchestrator-intelligence/requirement.md` — add R-ID
2. `agents/<id>/` per `docs/specs/AGENT_TEMPLATE.md`
3. `agents/_registry.py` — register AgentSpec
4. Tests with `Validates: R-xxx`
