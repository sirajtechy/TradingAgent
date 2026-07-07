# Product steering — MyTradingSpace

## Vision

Halal-screened US equity research platform: technical engines produce actionable BUY/WATCH signals with trader-strategy overlays, backtested without lookahead, surfaced in a Research Lab dashboard.

## Users

- **Operator (you):** daily backtest, review eligible names, human final decision
- **Autonomous loops:** triage → plan → implement low-risk features; daily ops run backtests and sync registry

## Core product surfaces

| Surface | Purpose |
|---------|---------|
| `./bin/mts daily` | Full-universe technical backtest → `master_pilot.json` |
| Research Lab dashboard | Backtest matrix, Phoenix board, signals, eligible export |
| `./bin/mts analyze --fusion full` | Multi-agent breakdown for single ticker |
| `agents-knowledge-hub/` | Operator reference for rules and engines |

## Universe

- ~1,223 halal tickers across 11 GICS sectors
- Source: `data/input/master_data/halal_sector_full_universe.json`

## Signal philosophy

- **Phoenix:** trend continuation (hard filters, Stage 2, patterns)
- **Recovery / Elder / pathways:** alternate entries without violating no-lookahead
- **Live:** `enrichment_strict` (PASS gate) for bullish
- **Backtest research:** `technical_recall` for full-stack recall measurement

## Human boundaries (never automate)

- Merge to `main`
- Live broker orders
- Fusion weight changes without quant-risk review
- Final buy/hold/avoid decision

## Roadmap epics

See `.loop/roadmap.yaml` — EPIC-001 orchestrator, EPIC-004 strategies, EPIC-005 STD + autonomous ops.
