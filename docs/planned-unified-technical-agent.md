# Planned: Unified Technical Agent

**Status:** Active design — **next implementation track** (documentation phase complete)  
**Last updated:** 2026-06-19  
**Related:**
- [confusion-matrix-backtest-plan.md](./confusion-matrix-backtest-plan.md) — evaluation / TP·FP·TN·FN framework
- [planned-atr-sma50-exit-ladder.md](./planned-atr-sma50-exit-ladder.md) — deferred exit ladder (resilience extension)
- [MULTI_AGENT_CONTRACT.md](./MULTI_AGENT_CONTRACT.md) — agent envelope pattern
- [specs/PHOENIX_AGENT_SPEC.md](./specs/PHOENIX_AGENT_SPEC.md) — Phoenix core engine

---

## Executive summary

MyTradingSpace today runs **Phoenix** as the daily technical engine and treats **Minervini / Moglen / Breitstein / McIntosh** as optional advisory overlays during deep analyze. The target architecture is a single **Technical Agent** that:

1. Is the **first guard rail** for every ticker (all price/MA/pattern/strategy rules in one pass).
2. Emits a **normalized envelope** with per-layer attribution (Phoenix + four strategies + blend).
3. Produces **confusion-matrix buckets** (TP / FP / TN / FN) per layer and fused technical signal.
4. **Gates enrichment** — fundamental, macro, news, insider, sentiment, geopolitics run only on technical PASS tickers.
5. Feeds **final fused BUY** lists into rigorous historical backtests to validate the full stack.

Phoenix hard filters remain **binary gates** inside the Technical Agent; they are not replaced by strategy modules.

---

## Problem statement

| Today | Target |
|-------|--------|
| `./bin/mts daily` → Phoenix only → `master_pilot.json` | Daily → **Technical Agent** → `technical_pass.json` + enriched pilot |
| Strategies run on `--strategy-profile blend` in analyze only | Strategies always run inside Technical Agent |
| `pipeline_full` runs all agents on every ticker | Enrichment agents run only on technical PASS |
| Confusion matrix = Phoenix + FA only | Matrix A (technical layers) → B (+ FA) → C (+ intelligence) → D (final BUY) |
| Extension = `% above SMA50` | Resilience score adds ADR, leader rank, later ATR ladder (deferred) |

---

## Pipeline topology

```mermaid
flowchart TB
    U[Universe tickers] --> TA[Technical Agent]

    subgraph TA["Technical Agent (facade)"]
        HF[Phoenix hard filters]
        PX[Phoenix pipeline: stage · patterns · entry · risk · extension]
        ST4[4 strategy modules + blend meta]
        HF -->|fail| REJ[technical_signal = bearish / REJECT]
        HF --> PX --> ST4 --> FUSE[technical_fusion]
    end

    TA -->|PASS: BUY/WATCH + fusion rules| ENR[Enrichment agents]
    TA -->|FAIL| SKIP[Skip enrichment — log reason]

    subgraph ENR["Enrichment (pipeline_full subset)"]
        FA[Fundamental]
        MAC[Macro · News · Insider · Sentiment · Geopolitics]
    end

    ENR --> FINAL[fusion_full → final BUY list]
    FINAL --> BT[Historical backtest]
    BT --> CM[Confusion matrices per layer + fused]
```

---

## How Phoenix hard filters and strategies fit together

### Phoenix (core engine)

LangGraph pipeline (`agents/phoenix/graph.py`):

```
fetch_data → apply_hard_filters → classify_stage → detect_patterns
  → evaluate_entry → compute_risk → build_score → render_report
```

**Hard filters** (`agents/phoenix/filters.py`) — binary, fail-fast:

1. Price **above 200-day SMA**
2. Price **≥ 50% above 52-week low**

Failure → `signal = AVOID`, no pattern/entry work.

**Soft logic:** Stage 2, VCP/flat base/tight flag patterns, entry types, stop/T1/T2, composite score, extension guardrail (`pct_above_sma50`, chase_risk).

### Four strategy modules (overlays)

All consume `StrategyContext`: Polygon snapshot, `phoenix_result`, optional `fund_result`, SPY snapshot.

| Module | Trader lineage | Adds |
|--------|----------------|------|
| `minervini` | Mark Minervini (SEPA) | Trend template (10 checks), VCP quality, catalyst, chase guard |
| `moglen` | Richard Moglen (TraderLion) | SPY regime (21 EMA), RMV15 tightness, gap/super-gap setup pack |
| `breitstein` | Lance Breitstein (Trillium/SMB) | VWAP persistence, rangebound filter, capitulation reversal |
| `mcintosh` | Steve McIntosh (concentration) | Leader rank, starter/pyramid position tiers |

Registry: `agents/strategies/common/registry.py`  
Blend meta: `agents/strategies/fusion.py` → `high_conviction_swing`, `consensus_entry_triggers`, `blend_signal`, etc.

**Relationship:** Strategies **refine** Phoenix; they do not re-run hard filters. Minervini `chase_guard` wraps Phoenix `extension_guardrail`. Moglen/McIntosh use market regime from SPY snapshot.

---

## Technical Agent contract

Follows [MULTI_AGENT_CONTRACT.md](./MULTI_AGENT_CONTRACT.md). Proposed native output (before envelope adapter):

```json
{
  "agent_id": "technical",
  "ticker": "NVDA",
  "as_of_date": "2025-09-01",
  "signal": "bullish",
  "score": 78.0,
  "confidence": "high",
  "abstain": false,
  "hard_gates_passed": true,
  "hard_gate_reason": null,
  "phoenix": {
    "signal": "BUY",
    "score": 82,
    "stage": 2,
    "pattern": "VCP",
    "hard_filter_passed": true,
    "extension_guardrail": { "chase_risk": "low" },
    "entry": { "entry_price": 120.5 },
    "risk": { "stop_price": 112.0, "target_1": 135.0 }
  },
  "strategy_layers": {
    "minervini": { "signal": "bullish", "entry_trigger": true, "score": 74 },
    "moglen": { "signal": "bullish", "regime_ok": true, "entry_trigger": true },
    "breitstein": { "signal": "bullish", "above_vwap": true, "entry_trigger": true },
    "mcintosh": { "signal": "bullish", "position_tier": "full", "entry_trigger": true }
  },
  "technical_fusion": {
    "blend_signal": "bullish",
    "blend_score": 76.5,
    "consensus_entry_triggers": 4,
    "high_conviction_swing": true,
    "resilience_score": 74,
    "pass_enrichment": true,
    "pass_reason": "Phoenix BUY + 4/4 entry triggers + blend bullish"
  },
  "disqualifiers": [],
  "warnings": [],
  "data_quality": "good"
}
```

### Signal mapping

| Internal | Envelope `signal` |
|----------|-------------------|
| Phoenix BUY + fusion pass | `bullish` |
| Phoenix WATCH or partial consensus | `neutral` (or `bullish` if `pass_enrichment` true — tunable) |
| Hard filter fail / AVOID / blend bearish | `bearish` |

### Technical PASS (enrichment gate) — default rules (tunable)

All must hold:

1. `hard_gates_passed == true`
2. Phoenix `signal ∈ {BUY, WATCH}`
3. `technical_fusion.blend_signal != "bearish"`
4. **Consensus:** `consensus_entry_triggers >= 2` **OR** (`minervini.entry_trigger` **AND** `moglen.regime_ok`)

WATCH-only tickers may PASS with reduced `resilience_score` and smaller default size (McIntosh tier).

### Resilience score (0–100)

Weighted blend of move potential / setup quality (no lookahead):

| Component | Source | Weight (initial) |
|-----------|--------|------------------|
| Phoenix score + pattern quality | `phoenix.score`, VCP match | 30% |
| Minervini trend template pass count | `/10` | 20% |
| Moglen RMV tight + regime | `rmv15`, `regime_ok` | 15% |
| McIntosh leader rank | `leader_rank_score` | 20% |
| Extension penalty | Phoenix chase_risk elevated → −15 | 15% |

Future: add `extension_atr_sma50` from [planned-atr-sma50-exit-ladder.md](./planned-atr-sma50-exit-ladder.md) as exit-side resilience (deferred).

---

## Confusion matrix integration

See [confusion-matrix-backtest-plan.md](./confusion-matrix-backtest-plan.md).

### Evaluation layers

| Matrix ID | Prediction source | Purpose |
|-----------|-------------------|---------|
| **A0** | Phoenix alone | Baseline (exists today as `signal_correct_phoenix`) |
| **A1–A4** | Each strategy `entry_trigger` / signal | Which overlay adds TP |
| **A5** | `technical_fusion` | Unified technical gate quality |
| **B** | Phoenix + FA fusion | Fundamental enrichment value |
| **C** | `fusion_full` | Full intelligence stack |
| **D** | Final production BUY | End-to-end validation |

### Ground truth

Reuse existing target-hit logic (`agents/orchestrator/backtest_phoenix.py`):

- Forward window from `signal_date` to `result_date`
- Bullish call **correct (TP)** if price hits Phoenix `target_1` (or configured target) within window
- Bullish call **incorrect (FP)** if target missed or stop hit first (define in matrix spec)
- Bearish/neutral on stocks that would have hit → FN / TN per matrix rules

### Success criteria (user intent)

1. **Technical fusion recall** ≥ Phoenix-only recall on same universe/dates.
2. **Precision** must not collapse — track MCC when tuning PASS rules.
3. **Attribution:** identify which strategy layer adds TP without FP inflation.
4. **Final BUY backtest:** if matrix D is mostly TP across walk-forward folds → full stack validated.

---

## Trader research map (internet / published methodology)

Encoded today vs future modules:

| Trader | Known for | Module |
|--------|-----------|--------|
| William O'Neil | CAN SLIM, pivot breakouts, RS | **Phoenix** (patterns, stage) |
| Stan Weinstein | 4-stage cycle, 30-week MA | **Phoenix** `stage_classifier` |
| Mark Minervini | SEPA, trend template, VCP, 7–8% stop | **minervini** |
| Richard Moglen | QQQ 21 EMA regime, RMV, theme leaders | **moglen** |
| Lance Breitstein | VWAP, no rangebound, capitulation | **breitstein** |
| Steve McIntosh | Leader concentration, pyramiding | **mcintosh** |
| Dan Zanger | 300%+ rel volume, chart patterns | *Future layer* |
| Jesse Livermore / Darvas | Pivots, box breakouts | *Philosophical overlap with Phoenix VCP* |

Common thread across successful swing traders: **regime → leaders → tight base → volume breakout → defined stop → manage winners.**

---

## Implementation phases

### Phase T1 — Facade + envelope (no pipeline break) ✅ implemented

**New:** `agents/technical/` — `analyze_technical()`, `build_technical_fusion()`, `envelope_from_unified_technical()`, registered as `technical` in `agents/_registry.py`.

- `analyze_technical(ticker, as_of_date, strategy_profile="blend")` — Phoenix once, strategies with cached snapshots
- Unit tests: `tests/test_technical_agent.py`

**Daily pipeline:** `./bin/mts daily` now embeds Technical Agent in backtest periods and writes `technical_pass.json` beside `master_pilot.json`.

### Phase T2 — Confusion matrix extension ✅ implemented

- `backtest_phoenix.py` — per-period technical + strategy signals and `signal_correct_*` labels
- `core/evaluation/confusion.py` — `build_confusion_payload()`, MCC in metrics
- Pilot scripts emit `cumulative.by_agent` in `confusion_matrix.json`

### Phase T3 — Enrichment gating ✅ implemented

- `pipeline_full.py` — `technical_pass_only=True` (default)
- `pipelines/analyze.py` — `fusion=technical`; full mode respects gate

### Phase T4 — Daily sidecar ✅ implemented

- Master ticker rows: `technical_signal`, `pass_enrichment`, `resilience_score`, `technical_fusion`
- `pipelines/technical_pass.py` + daily write of `technical_pass.json`

### Phase T5 — Walk-forward baseline ✅ implemented

- `core/evaluation/walk_forward.py`
- `data/config/backtest_specs/technical_pass_v1.json`
- `tests/test_confusion_matrix.py`

**Remaining (optional):** Research Lab UI heatmap for `by_agent` matrices; full `pipeline_full` historical backtest loop; GitHub Action matrix regression.

---

## File plan

| Path | Action |
|------|--------|
| `agents/technical/__init__.py` | New package |
| `agents/technical/service.py` | `analyze_technical()` facade |
| `agents/technical/fusion.py` | PASS rules, resilience score |
| `agents/technical/models.py` | `TechnicalResult` dataclass |
| `agents/orchestrator/agent_envelope.py` | `envelope_from_technical()` |
| `agents/_registry.py` | Register `technical` agent id |
| `pipelines/analyze.py` | Technical-first gating (T3) |
| `agents/orchestrator/backtest_phoenix.py` | Multi-layer matrix (T2) |
| `tests/test_technical_agent.py` | PASS rules, envelope shape |

---

## Operator notes

- **Point-in-time:** Technical Agent uses Polygon bars ≤ `as_of_date` — same as Phoenix. Safe for historical backtest.
- **Strategies:** Reuse cached `phoenix_result`; do not re-invoke Phoenix inside each strategy when called from facade.
- **Fundamental in technical pass:** Minervini catalyst optionally uses `fund_result`; default technical scan is **price-only** (FA comes in enrichment).
- **Deferred:** ATR/SMA50 exit ladder and SSRN 151 catalog — see sibling planned docs; do not block T1–T3.

---

## References

- `agents/phoenix/filters.py` — hard gates
- `agents/strategies/service.py` — strategy orchestration
- `agents/strategies/fusion.py` — blend meta-signals
- `agents/orchestrator/pipeline_full.py` — full enrichment (today: no gating)
- `docs/BACKTEST_PLAYBOOK.md` — no-lookahead backtest commands
