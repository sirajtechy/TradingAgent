# Phoenix Agent & Patterns

## Purpose

Phoenix is the core technical engine. It evaluates price structure, volume, stage, and chart patterns to produce a **BUY / WATCH / AVOID** signal with a 0–100 score, entry price, stop, and targets.

**Primary code:** `agents/phoenix/`

---

## Hard filters (binary gates)

**File:** `agents/phoenix/filters.py`

Both must pass before any pattern analysis. Failure → immediate **AVOID**.

| # | Rule |
|---|------|
| 1 | Price above 200-day SMA |
| 2 | Price ≥ 50% above 52-week low |

These are not soft score components — a ticker that fails either gate gets AVOID regardless of pattern quality.

---

## Stage classification

**File:** `agents/phoenix/stage_classifier.py`

Weinstein-style stages:

| Stage | Label | Score pts |
|-------|-------|-----------|
| 1 | Basing | 3 |
| 2 | Advancing | 10 |
| 3 | Topping | 2 |
| 4 | Declining | 0 |

Default config (`stage2_only`) fail-fasts if not Stage 2. Recovery and Elder pathways can relax Stage-2 requirements downstream in Minervini/Moglen.

---

## Composite scoring

**File:** `agents/phoenix/scoring.py`

Score range 0–100. **No RSI, MACD, Bollinger, or Stochastics** in Phoenix score — price + volume only.

| Component | Max pts | Sub-components |
|-----------|---------|----------------|
| Volume | 40 | vol trend (15), breakout vol (15), base dry-up (10) |
| Price structure / MA | 30 | above 200 DMA (10), MA alignment (8), MA slopes (7), proximity to MA20 (5) |
| Pattern | 20 | confirmed (12), confidence (5), recency (3) |
| Stage | 10 | stage-based |

**Signal mapping:**

| Score | Signal |
|-------|--------|
| ≥ 70 | BUY |
| ≥ 50 | WATCH |
| < 50 | AVOID |

Configurable via `PhoenixSettings.buy_threshold` / `watch_threshold`.

---

## Risk & entry

**Files:** `agents/phoenix/risk.py`, `agents/phoenix/entry.py`

- Stop: LOC (low-of-consolidation) style
- Targets: T1, T2 based on pivot/risk
- Entry types mapped from detected pattern
- Backtest target: typically +5% (`backtest_target_price`) for confusion labeling

---

## Pattern registry

**File:** `agents/phoenix/patterns/__init__.py` → `detect_all_patterns()`

All detectors run; best match wins by **highest confidence**, ties broken by **priority** (lower number = higher priority).

| Priority | Pattern | File | Summary |
|----------|---------|------|---------|
| 1 | VCP | `vcp.py` | Volatility Contraction Pattern (Minervini primary) |
| 2 | Darvas Box | `darvas_box.py` | Stair-step consolidation breakout |
| 3 | Flat Base | `flat_base.py` | 4–24 week sideways base, <15% depth, vol contracting |
| 4 | Tight Flag | `tight_flag.py` | Sharp flagpole + tight consolidation + volume dry-up |
| 5 | Shakeout | `shakeout.py` | False breakdown below support, snap back |
| 6 | Pullback to MA10/MA20 | `pullback.py` | Healthy retrace after prior breakout |
| 7 | Pocket Pivot | `pocket_pivot.py` | Up-day volume > max down-day volume (10 sessions) |
| 8 | Buyable Gap-Up | `gap_up.py` | Gap continuation with volume |

Returns `PatternMatch`: `pattern_name`, `confirmed`, `volume_confirmed`, `pivot_price`, `confidence`, `description`.

---

### Darvas Box (S-02)

**File:** `agents/phoenix/patterns/darvas_box.py`

- Prior advance: high in first third of window ≥ 8% above low
- Box: 3–40 bars, depth 1–15%, no new high during box (wick tolerance 0.2%)
- Breakout: close > box top on volume ≥ 1.5× box avg AND ≥ 1.2× 20-day avg
- Extension cap: >5% above box top without volume → skip

---

### Pocket Pivot (S-03)

**File:** `agents/phoenix/patterns/pocket_pivot.py`

- Last bar must be up-day (close > open)
- Last bar volume > maximum down-day volume in prior 10 sessions
- As primary pattern: also requires volume ≥ 1.2× 20-day average for full confidence

Also exposed as **supplemental** signal (see below).

---

### Buyable Gap-Up (S-08)

**File:** `agents/phoenix/patterns/gap_up.py`

- Gap ≥ 3% (open vs prior close)
- Volume ≥ 2× 20-day average
- Close in upper half of bar range

---

### VCP, Flat Base, Tight Flag, Shakeout, Pullback

Legacy Phoenix patterns from the original trader playbook. VCP gets a +10 resilience bonus when confirmed in technical fusion.

---

## Supplemental patterns (parallel detectors)

**File:** `agents/technical/supplemental_patterns.py`

Attached to Phoenix result *after* primary pattern selection. Used for entry pathways and `technical_recall` backtests.

| Key | Detector | Confirmed when |
|-----|----------|---------------|
| `supplemental_patterns.pocket_pivot` | `detect_pocket_pivot()` | Up-day vol > max down-day vol (10d) |
| `supplemental_patterns.buyable_gap_up` | `detect_buyable_gap_up()` | Gap ≥3%, vol ≥2×, upper-half close |
| `supplemental_patterns.td9_buy_setup` | `detect_td_buy_setup()` | TD9 bearish exhaustion + bullish flip |
| `mcclellan` | `mcclellan_from_snapshot()` | 19/39 EMA spread on index net advances |

These do not replace the primary `pattern` field but can upgrade AVOID → WATCH via entry pathways.

---

## TD Sequential (S-07)

**File:** `agents/strategies/common/td_sequential.py`

Simplified Tom DeMark buy timing:

1. Count 9 consecutive closes below close[4] (bearish TD9)
2. Confirm first bullish flip: close > close[4] on signal bar

Returns `{ confirmed, bearish_count, bullish_flip }`.

---

## McClellan Oscillator proxy (S-05)

**File:** `agents/strategies/common/mcclellan.py`

Breadth proxy without external A/D feed:

- Net advances: +1 / −1 per index session
- Fast EMA(19) − Slow EMA(39) = oscillator
- `supportive` when oscillator rising or > 0

Used in recovery regime diagnostics and attached to Phoenix export.

---

## Phoenix export fields (key)

| Field | Description |
|-------|-------------|
| `signal` | BUY / WATCH / AVOID |
| `score` | 0–100 composite |
| `hard_filter_passed` | bool |
| `hard_filter_reason` | failure text if false |
| `pattern` | best PatternMatch dict |
| `stage` | stage number + label |
| `risk` | stop, targets, position hints |
| `extension_guardrail` | chase risk + metrics |
| `phoenix_entry_mode` | standard / recovery_upgrade / weekly_impulse / darvas_breakout / … |
| `phoenix_entry_paths` | list of active pathway tags |
| `elder_impulse` | weekly/daily impulse subscores |
| `supplemental_patterns` | pocket pivot, BGU, TD9 |
| `mcclellan` | breadth proxy on SPY |
