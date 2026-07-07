# Backtesting & Evaluation

## Purpose

Historical evaluation of technical signals vs forward **target-hit** outcomes. Default mode is **technical-only** — no FA, macro, news, or other intelligence agents.

---

## No-lookahead contract

Every `master_pilot.json` manifest includes:

> Technical agents use `as_of_date` equal to `signal_date` only. Forward prices after `signal_date` are used **only** for outcome labeling (target hit).

- **Signal date:** the date you are "standing on" for all indicators
- **Result date:** signal_date + `eval_days` (default **15** trading days)
- **Target:** typically +5% from entry (`backtest_target_price`, `hypothetical_long_profit_pct_to_backtest_target`)

---

## Confusion matrix

Each ticker × agent gets a bucket:

| Bucket | Meaning (long-only) |
|--------|---------------------|
| **TP** | Directional bullish signal AND target hit |
| **FP** | Directional bullish signal AND target missed |
| **FN** | Target hit but signal was neutral (missed winner) |
| **TN** | Bearish signal AND target missed (rare in long-only) |
| **neutral** | No directional signal — abstention |

Agents evaluated in unified backtest:

`technical`, `phoenix`, `elder`, `stine`, `minervini`, `moglen`, `breitstein`, `mcintosh`

Phoenix is typically all-neutral in technical-only mode (AVOID/WATCH don't map to directional unless using phoenix-specific profiles).

Metrics per agent: TP, FP, FN, TN, precision, recall, F1, abstention rate, MCC.

---

## Backtest signal profiles

**File:** `agents/technical/backtest_signal.py`

| Profile | Use case |
|---------|----------|
| `enrichment_strict` | Live parity — PASS gate required for bullish |
| `phoenix_recall` | Measure Phoenix BUY/WATCH recall vs target hit |
| `phoenix_watch_bull` | Treat WATCH as bullish |
| `phoenix_buy_only` | Strictest Phoenix — BUY only |
| `technical_recall` | **Default for rigorous work** — full stack including pathways and strategy triggers |

Set via `--backtest-signal-profile` on pilot scripts.

---

## Primary scripts

| Script | Purpose |
|--------|---------|
| `scripts/backtests/run_master_data_parallel_pilot.py` | Full halal universe, parallel by sector |
| `scripts/backtests/run_halal_sector_month_pilot.py` | Single-sector pilot |
| `scripts/backtests/run_it_month_sweep.py` | Multi-date IT sector sweep |

### Full universe command

```bash
python3 scripts/backtests/run_master_data_parallel_pilot.py \
  --signal-date YYYY-MM-DD \
  --master-json data/input/master_data/halal_sector_full_universe.json \
  --merged-output data/output/trading_runs/unified_master_<date>/master_pilot.json \
  --backtest-signal-profile technical_recall \
  --sector-jobs 11 --workers 8 --period-workers 2 --cleanup-staging
```

### Shorthand via CLI

```bash
./bin/mts lab unified                    # full universe + dashboard
./bin/mts lab sector --sector "Information Technology" --date 2025-07-01
./bin/mts daily                          # daily production pipeline
```

---

## Output artifact: master_pilot.json

**Typical path:** `data/output/trading_runs/unified_master_<date>/master_pilot.json`

| Top-level key | Content |
|---------------|---------|
| `schema_version` | e.g. 1.0.0 |
| `run_id` | unique hash id |
| `manifest` | signal_date, eval_days, sectors, ticker count, profile, no-lookahead statement |
| `confusion_matrix` | cumulative by_agent + overall + diagnostics |
| `tickers` | dict keyed by symbol — full per-ticker row |
| `elapsed_sec` | wall time |

### Per-ticker row (selected fields)

| Field | Description |
|-------|-------------|
| `phoenix_signal` | BUY / WATCH / AVOID |
| `phoenix_score` | 0–100 |
| `technical_signal` | bullish / bearish / neutral |
| `technical_score` | blended score |
| `pass_enrichment` | PASS gate result |
| `resilience_score` | 0–100 |
| `pattern_name` | best Phoenix pattern |
| `target_hit` | bool — did +5% target hit in eval window? |
| `signal_correct_technical` | TP labeling helper |
| `signal_correct_elder` | per-agent correctness |
| `extension_guardrail` | chase risk block |
| `technical_fusion` | full fusion meta |

---

## Registry & ingest

**SQLite DB:** `data/output/backtest_registry/backtests.sqlite`  
**Ingest:** `core/persistence/ingest.py` → `finalize_backtest_ingest()`

Runs auto-ingest after sector merge in pilot scripts. Manual rescan:

```bash
python3 -m cli backtest sync
# or
./bin/mts backtest sync
```

**Deep link format:**

```
http://localhost:3055/research/backtests?run=data/output/trading_runs/unified_master_<date>/master_pilot.json
```

Function: `dashboard_backtest_url(run_key)` in `ingest.py`

---

## Orchestrator backtest runner

**File:** `agents/orchestrator/backtest_phoenix.py`

- Runs Phoenix + strategy layers per ticker
- Applies `derive_backtest_signal()` with chosen profile
- Labels target hit using forward prices only
- Builds per-agent confusion buckets via `core/evaluation/technical_confusion.py`

---

## Environment requirements

- `POLYGON_API_KEY` — OHLCV for Phoenix and target-hit labeling
- `PHOENIX_POLYGON_ONLY=1` — block Yahoo fallback (recommended for backtests)
- Sector parallel runs need sufficient API rate headroom

---

## IT month sweep

**Script:** `scripts/backtests/run_it_month_sweep.py`

Runs multiple signal dates across Information Technology sector for regression testing after strategy changes (e.g. Elder first-green rules). Delete stale `technical_recall` artifacts before re-running after logic changes.
