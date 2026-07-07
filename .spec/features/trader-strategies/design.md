# Design — Trader Strategies

## Architecture

```
Orchestrator backtest worker
    → for each strategy_id in STRATEGY_IDS:
        strategies/<id>/run.py
    → StrategySignal { signal, confidence, reasons[], metadata }
    → merge into ticker result JSON
```

## Module map

| ID | Path | Patterns |
|----|------|----------|
| minervini | `agents/strategies/minervini/` | VCP, trend template |
| moglen | `agents/strategies/moglen/` | Darvas, pocket pivot |
| breitstein | `agents/strategies/breitstein/` | CANSLIM proxy |
| mcintosh | `agents/strategies/mcintosh/` | McClellan proxy |
| elder | `agents/strategies/elder/` | Triple screen |
| stine | `agents/strategies/stine/` | TD Sequential, BGU |

## Correctness properties

| ID | Property |
|----|----------|
| P-STR-001 | Each module returns valid StrategySignal schema |
| P-STR-002 | Independent modules: failure in one does not block others |
| P-STR-003 | Bullish count in dashboard matches strategy signal enum |
| P-STR-004 | All calculations use bars ≤ signal_date |

## Integration points

- `agents/orchestrator/backtest_phoenix.py` — parallel strategy invocation
- `entry_pathways.py` — pathway tags may reference strategy alignment
- Dashboard Research Lab — strategy breakdown columns

## Testing strategy

- Unit per strategy with frozen fixtures
- `tests/test_strategies*.py`, `tests/test_stine*.py`, etc.
- V3 sweep: one month × subset tickers with strategy counts > 0
