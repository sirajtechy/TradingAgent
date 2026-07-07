# Intelligence Agents

These agents run in the **full pipeline** (FA + macro + news + …) but are **excluded from technical-only backtests**. They feed the orchestrator fusion layer for live research and full-mode analysis.

**Registry:** `agents/_registry.py`

---

## Agent overview

| Agent ID | Description | Data source | Code |
|----------|-------------|-------------|------|
| `fundamental` | Fundamental scoring (quality, growth, value) | yfinance / FMP | `agents/fundamental/` |
| `macro` | Macroeconomic session indicators | FRED | `agents/macro/` |
| `market_summary` | Market-wide snapshot (VIX, sectors) | Internal data client | `agents/market_summary/` |
| `news` | Headlines, analyst grades, price targets | FMP (+ Finnhub composite) | `agents/news/` |
| `insider` | Insider buying/selling activity | SEC EDGAR + FMP | `agents/insider/` |
| `sentiment` | Multi-dimension sentiment aggregation | Various | `agents/sentiment/` |
| `geopolitics` | Geopolitical risk scanner | FMP + LLM | `agents/geopolitics/` |

Each agent exposes:

- `analyze(...)` — native result dict
- `to_envelope(...)` — standardized agent envelope for fusion

Helper: `analyze_and_envelope(agent_id, ticker, as_of_date)` in `_registry.py`

---

## Fundamental agent

**Path:** `agents/fundamental/`

Scores ticker fundamentals for quality/growth/value dimensions. Output feeds:

- Orchestrator FA fusion
- Minervini `catalyst.py` (catalyst score boost when fund data available)

Envelope: `envelope_from_fundamental()` in `core/contracts/envelope.py`

---

## Macro agent

**Path:** `agents/macro/`

Market-level macro session analysis via FRED economic data.

- Entry: `analyze_market(as_of_date=...)`
- Rules engine: `agents/macro/rules.py`
- Fallback: `yfinance_fallback.py`

Not ticker-specific — same macro context for all names on a given date.

---

## Market summary agent

**Path:** `agents/market_summary/`

Broad market health snapshot: VIX level, sector rotation signals, macro cross-checks.

- Entry: `analyze_market(as_of_date=...)`
- Data: `data_client.py`
- Rules: `rules.py`

---

## News agent

**Path:** `agents/news/`

Ticker-level news analysis:

- Headlines recency and sentiment
- Analyst grade changes
- Price target revisions

Clients: FMP primary, Finnhub composite fallback.

Graph-based pipeline: `graph.py`  
Rules: `rules.py`

---

## Insider agent

**Path:** `agents/insider/`

Tracks insider Form 4 activity:

- Net buying/selling patterns
- Cluster buys
- Officer vs director activity

Clients: SEC EDGAR (`edgar_client.py`) + FMP composite.

**Note:** Stine strategy was designed to eventually incorporate insider buy-side confirmation — deferred for now.

---

## Sentiment agent

**Path:** `agents/sentiment/`

Multi-dimension sentiment aggregator combining available sentiment signals into a unified score.

Modules: `service.py`, `rules.py`, `graph.py`, `adapter.py`

---

## Geopolitics agent

**Path:** `agents/geopolitics/`

Geopolitical risk scanner using FMP news/data feeds with optional LLM interpretation.

- Market-level (not per-ticker)
- Graph pipeline: `graph.py`
- Rules: `rules.py`

---

## Orchestrator fusion (full mode)

**Files:** `agents/orchestrator/pipeline_full.py`, `agents/orchestrator/agent_envelope.py`

In full pipeline mode:

1. Technical agent runs (Phoenix + strategies)
2. Intelligence agents run in parallel or sequence
3. `fuse_by_mode()` combines envelopes into final fusion signal
4. Agent breakdown exported for dashboard analyze page

The **Analyze** page (`/research/analyze`) can run individual agents or full fusion for a ticker + date.

---

## Agent analyze page

**URL:** `/research/analyze?ticker=AAPL&date=2026-06-25&fusion=full`

Runs on-demand analysis via `/api/analyze` — useful for debugging individual agent outputs without a full backtest.

Agent order in UI: phoenix → fundamental → macro → market_summary → geopolitics → news → insider → sentiment

---

## When to use intelligence agents

| Scenario | Agents needed |
|----------|---------------|
| Daily technical backtest | Technical only |
| Confusion matrix / strategy tuning | Technical only |
| Full conviction trade research | All agents |
| Minervini catalyst boost | fundamental (optional) |
| Stine insider confirmation (future) | insider |

Technical-only mode is intentional for rigorous TA evaluation — adding FA/news would confound pattern recall measurement.
