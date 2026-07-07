# Agents Knowledge Hub

Reference documentation for everything built in **MyTradingSpace** — agents, strategies, patterns, fusion logic, backtesting, and the Research Lab dashboard.

**Engineering contract (STD):** [.spec/README.md](../.spec/README.md) — requirement/design/task triplets, validation suites, loop integration.  
This hub is the **human-readable rule reference**; `.spec/` is the **traceable engineering spec**.

Use this hub when you want to remember *what exists*, *how it connects*, and *where the code lives* without spelunking the repo.

---

## Start here (consolidated — shareable rule scaffold)

**[phoenix-and-strategies.md](./phoenix-and-strategies.md)** — Complete implementation spec: every Phoenix rule, pattern, strategy trigger, fusion gate, and backtest profile with **Rule IDs**, **IF/THEN logic**, **thresholds**, and **source files**. Designed to share with others who need to replicate the system.

**STD mapping:** Rule IDs (PX-*, STR-*, FUS-*, BT-*) map to R-* IDs in `.spec/features/*/requirement.md`.

---

## Quick map

| Topic | Knowledge hub | STD feature folder |
|-------|---------------|-------------------|
| Phoenix + patterns | [phoenix-and-patterns.md](./phoenix-and-patterns.md) | `.spec/features/phoenix-engine/` |
| Six trader strategies | [trader-strategies.md](./trader-strategies.md) | `.spec/features/trader-strategies/` |
| Fusion + pathways | [technical-fusion-and-entry-pathways.md](./technical-fusion-and-entry-pathways.md) | `.spec/features/technical-fusion/` |
| Backtest + registry | [backtesting-and-evaluation.md](./backtesting-and-evaluation.md) | `.spec/features/backtest-evaluation/` |
| Orchestrator + intelligence | [intelligence-agents.md](./intelligence-agents.md) | `.spec/features/orchestrator-intelligence/` |
| Daily ops + loop | [dashboard-cli-and-data.md](./dashboard-cli-and-data.md) | `.spec/features/autonomous-ops/` |
| Architecture | [architecture-and-pipeline.md](./architecture-and-pipeline.md) | `.spec/steering/` |

---

## Agent inventory (at a glance)

### Technical stack (backtest + live TA)

| ID | Role | Code |
|----|------|------|
| `phoenix` | Pattern + stage + score engine (BUY/WATCH/AVOID) | `agents/phoenix/` |
| `technical` | Unified wrapper: Phoenix → strategies → fusion | `agents/technical/service.py` |
| `minervini` | SEPA trend template + VCP quality | `agents/strategies/minervini/` |
| `moglen` | Regime-first momentum (RMV, setup pack) | `agents/strategies/moglen/` |
| `breitstein` | VWAP + trend character execution | `agents/strategies/breitstein/` |
| `mcintosh` | Leader rank + position tiers | `agents/strategies/mcintosh/` |
| `elder` | Weekly impulse, first-green-after-pullback | `agents/strategies/elder/` |
| `stine` | 30-week MA superstock gate | `agents/strategies/stine/` |

### Intelligence stack (full pipeline only)

| ID | Role | Code |
|----|------|------|
| `fundamental` | FA scoring | `agents/fundamental/` |
| `macro` | FRED macro session | `agents/macro/` |
| `market_summary` | VIX, sectors, macro snapshot | `agents/market_summary/` |
| `news` | FMP headlines, grades, PT | `agents/news/` |
| `insider` | SEC Form 4 / FMP insider | `agents/insider/` |
| `sentiment` | Multi-dimension sentiment | `agents/sentiment/` |
| `geopolitics` | Geopolitical risk scanner | `agents/geopolitics/` |

Registry source of truth: `agents/_registry.py`

---

## Signal flow (one ticker)

```
Polygon OHLCV (as_of_date = signal_date)
    │
    ▼
Phoenix graph (hard filters → stage → patterns → score → BUY/WATCH/AVOID)
    │
    ▼
Recovery upgrade? (AVOID → WATCH if broad recovery + ticker reclaim)
    │
    ▼
Elder impulse + supplemental patterns (pocket pivot, BGU, TD9, McClellan)
    │
    ▼
Strategy layers (blend profile: all 6 traders)
    │
    ▼
Entry pathways (AVOID → WATCH for alternate paths)
    │
    ▼
Technical fusion (PASS enrichment gate, resilience score)
    │
    ▼
technical_signal: bullish | bearish | neutral
```

Backtests use `technical_recall` or other profiles — see [backtesting-and-evaluation.md](./backtesting-and-evaluation.md).

---

## Key conventions

- **No lookahead:** All agents use bars on or before `as_of_date`. Forward prices are used *only* for target-hit labeling in backtests.
- **Live vs backtest:** Live uses `enrichment_strict` (PASS gate). Backtests often use `technical_recall` to measure full-stack recall.
- **Long-only matrix:** In technical-only backtests, Phoenix AVOID/WATCH map to neutral unless an entry pathway or strategy trigger fires.
- **Strategy profile:** `blend` / `all` runs all six traders; individual IDs run one layer only.

---

## Related docs elsewhere in repo

- Daily ops cheat sheet: `Trading-Journals/DailyCommands.md`
- Backtest registry internals: `docs/BACKTEST_REGISTRY.md`
