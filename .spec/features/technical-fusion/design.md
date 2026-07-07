# Design — Technical Fusion

## Architecture

```
PhoenixResult + strategy signals + market context
    → entry_pathways.evaluate()
    → recovery_regime.evaluate()
    → fusion_gate(profile)
    → { pass: bool, pathways[], enrichment, technical_signal }
```

## Module map

| Module | Role |
|--------|------|
| `agents/technical/fusion.py` | PASS gate, profile routing |
| `agents/technical/entry_pathways.py` | Pathway tags |
| `agents/technical/recovery.py` | Recovery regime |
| `agents/technical/unified.py` | Top-level technical agent |

## Correctness properties

| ID | Property |
|----|----------|
| P-FUS-001 | enrichment_strict PASS ⊆ technical_recall eligible |
| P-FUS-002 | Every PASS has documented reason trail |
| P-FUS-003 | Profile switch changes gate without changing Phoenix math |
| P-FUS-004 | Pathways deterministic for ticker+date |

## Profiles

| Profile | Use |
|---------|-----|
| `enrichment_strict` | Live-style PASS export |
| `technical_recall` | Full-stack backtest research |

## Testing strategy

- Unit: pathway and gate fixtures
- Integration: master_pilot slice with both profiles on same date
- Validates tags in tests: `Validates: R-FUS-002`
