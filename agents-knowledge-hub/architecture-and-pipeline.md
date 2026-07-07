# Architecture & Pipeline

## Repo layout (agents)

```
agents/
├── _registry.py              # AgentSpec registry (analyze + envelope)
├── phoenix/                    # Core TA engine
├── technical/                  # Unified technical agent + fusion
├── strategies/                 # Six named trader modules + common/
├── orchestrator/               # Full pipeline, backtest phoenix runner
├── fundamental/                # FA agent
├── macro/                      # Macro agent
├── market_summary/             # Market-wide summary
├── news/                       # News analyst
├── insider/                    # Insider trades
├── sentiment/                  # Sentiment aggregator
├── geopolitics/                # Geopolitical risk
└── portfolio/                  # Portfolio sim, sizing, rebalancer
```

---

## Unified Technical Agent pipeline

**Entry point:** `agents/technical/service.py` → `analyze_technical()`

Execution order for each ticker:

1. **Phoenix analyze** — full LangGraph pipeline (`agents/phoenix/graph.py`)
2. **Recovery upgrade** — `maybe_upgrade_phoenix()` if AVOID + market recovery + ticker reclaim
3. **Elder impulse** — computed from snapshot, attached as `elder_impulse` on Phoenix result
4. **Trade enrichment** — extension guardrail, export fields (`trade_enrichment.py`)
5. **Supplemental patterns** — pocket pivot, BGU, TD9, McClellan (`supplemental_patterns.py`)
6. **Strategy layers** — `analyze_strategies()` with profile (`blend` = all six)
7. **Entry pathways** — tag provenance, optional AVOID → WATCH upgrades
8. **Technical fusion** — PASS gate, resilience score, blend signal
9. **Final signal** — `derive_technical_signal()` → bullish / bearish / neutral

Output model: `TechnicalResult` in `agents/technical/models.py`

---

## Phoenix LangGraph pipeline

**File:** `agents/phoenix/graph.py`

```
START
  → fetch_data           # Polygon OHLCV → PhoenixSnapshot
  → apply_hard_filters   # fail-fast → AVOID
  → classify_stage       # Stage 1/2/3/4
  → detect_patterns      # best pattern by confidence + priority
  → evaluate_entry       # entry type + entry price
  → compute_risk         # stop, targets, R/R
  → build_score          # 0–100 composite
  → render_report        # PhoenixSignal dict
END
```

Fail-fast exits skip pattern/scoring when hard filters or stage gates fail.

---

## Orchestrator modes

| Mode | File | What runs |
|------|------|-----------|
| Technical-only backtest | `agents/orchestrator/backtest_phoenix.py` | Phoenix + strategies, no FA/intelligence |
| Full intelligence backtest | `agents/orchestrator/backtest_intelligence.py` | All agents + fusion |
| Full live pipeline | `agents/orchestrator/pipeline_full.py` | Production multi-agent run |

Backtest runner maps each ticker to confusion buckets (TP/FP/TN/FN) vs a forward target-hit window.

---

## Strategy registry

**File:** `agents/strategies/common/registry.py`

| Profile value | Behavior |
|---------------|----------|
| `none` / `""` | No strategy layers |
| `minervini`, `moglen`, … | Single strategy |
| `blend`, `all` | All six: minervini, moglen, breitstein, mcintosh, elder, stine |

Each strategy receives a `StrategyContext`:

- `ticker`, `as_of_date`
- `snapshot`, `spy_snapshot` (cached bars)
- `phoenix_result` (prior Phoenix output)
- `fund_result` (optional, for Minervini catalyst)

Each returns `StrategySignal` with: `regime_ok`, `setup_detected`, `setup_type`, `entry_trigger`, `score`, `signal`, `subscores`, `disqualifiers`.

---

## Meta-signal fusion (strategy layer)

**File:** `agents/strategies/fusion.py` → `build_meta_signals()`

Derives cross-strategy meta fields consumed by technical fusion:

| Field | Meaning |
|-------|---------|
| `high_conviction_swing` | Minervini trigger + Moglen regime + score ≥ 65 |
| `gap_continuation` | Moglen earnings/super gap setup |
| `late_stage_avoidance` | Not Stage 2 or weak McIntosh rank |
| `intraday_confirmation_needed` | Minervini bullish but Breitstein timing pending |
| `concentration_candidate` | McIntosh trigger + Moglen regime |
| `active_attributions` | List of `strategy:setup_type` for fired triggers |
| `blend_score` | Average of strategy scores |
| `consensus_entry_triggers` | Count of strategies with `entry_trigger=True` |
| `blend_signal` | bullish (≥3 triggers + HCS) / neutral (≥2) / bearish |

---

## No-lookahead policy

- **Signal date = as_of_date** for all OHLCV, indicators, and pattern detection.
- **Forward window** (`eval_days`, default 15) uses prices *after* signal_date only to label `target_hit` and confusion buckets.
- Manifest includes `no_lookahead_statement` on every `master_pilot.json`.
- PIT (point-in-time) policy: `core/evaluation/pit_policy.py`

---

## Portfolio agent (separate from TA backtest)

**Path:** `agents/portfolio/`

Handles universe selection, scoring, sizing, rebalancing, and simulation. Used for portfolio research, not the daily technical backtest matrix.

---

## Extension guardrail

**File:** `agents/phoenix/extension.py` (attached via `trade_enrichment.py`)

Computes chase risk from recent price extension:

- Daily: 1d, 5d, 10d change
- Weekly: 1w, 4w change
- Distance from SMA20, pivot

Output: `chase_risk` = low | moderate | elevated, plus human-readable `extension_justification`.

Used in fusion resilience score (elevated chase → 0 pts on extension component).
