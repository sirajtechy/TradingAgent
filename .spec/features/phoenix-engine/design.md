# Design — Phoenix Engine

## Architecture

```
signal_date + ticker
    → data_fetch (Polygon OHLCV, as_of=signal_date)
    → indicators (DMA, RS, volume)
    → pattern_scan (VCP, Darvas, pocket pivot, BGU, TD, …)
    → score_engine (weighted components)
    → classify (BUY | WATCH | AVOID)
    → PhoenixResult JSON
```

**Implementation:** LangGraph in `agents/phoenix/graph.py`, patterns in `agents/phoenix/patterns/`.

## Module map

| Module | Responsibility |
|--------|----------------|
| `graph.py` | Graph definition, node wiring |
| `scoring.py` | Score weights, classification thresholds |
| `patterns/*.py` | Individual pattern detectors |
| `indicators.py` | DMA, RS, volume metrics |
| `data.py` | OHLCV fetch with as-of cutoff |

## Correctness properties

| ID | Property |
|----|----------|
| P-PHX-001 | Hard filters are evaluated before any score contribution |
| P-PHX-002 | If any hard filter fails, final class ≠ BUY |
| P-PHX-003 | All pattern functions receive bars truncated at signal_date |
| P-PHX-004 | Stage 2 fail prevents BUY even if score high |
| P-PHX-005 | Same ticker+date → identical output (deterministic) |

## Data contracts

**Input:** `{ ticker: str, signal_date: date, sector?: str }`

**Output (PhoenixResult):** `score`, `classification`, `hard_filter_passed`, `stage2_passed`, `patterns: dict`, `components: dict`

## Error handling

- Missing OHLCV → AVOID with reason, do not crash sector worker
- Partial bars → skip pattern, log warning

## Testing strategy

- Unit: each pattern module with fixture bars ending at signal_date
- Property: P-PHX-001–005 in `tests/test_phoenix*.py`
- Integration: V2 canary tickers in validation suite
