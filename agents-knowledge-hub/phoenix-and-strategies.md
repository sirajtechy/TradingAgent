# Phoenix Agent & Trader Strategies — Rule Scaffold

> **Shareable implementation spec** for MyTradingSpace technical stack.  
> Every rule is written so another developer (or another codebase) can replicate the same behavior without reading Python first.
>
> **Format:** `RULE-ID` · category · inputs · logic · thresholds · output · source file

---

## How to use this document

1. **Implement top-down:** Phoenix hard filters → stage → patterns → score → strategies → fusion → signal.
2. **No lookahead:** All indicators use bars where `bar_date <= signal_date`. Forward prices are for backtest labeling only.
3. **Copy thresholds exactly** from the [Master defaults](#master-defaults) table unless you are deliberately tuning.
4. **Rule IDs** are stable references for tests, tickets, and cross-team discussion (e.g. “Elder rule EL-004 failed for AAPL”).

### Rule block template

```
RULE-ID:   Unique identifier
Category:  phoenix | pattern | strategy | fusion | pathway | backtest
Inputs:    Required data (OHLCV fields, prior outputs)
Logic:     IF … THEN … (ordered, fail-fast where noted)
Thresholds: Numeric constants
Output:    Field names and values
Source:    Repo file path
```

---

## Master defaults

Consolidated from `agents/phoenix/config.py` and strategy modules.

| Parameter | Value | Used by |
|-----------|-------|---------|
| Volume breakout multiple | **2.0×** 20-day avg | Phoenix VCP, scoring |
| Volume dry-up threshold | **0.75** | Phoenix base detection |
| Volume lookback | **20** bars | Phoenix |
| Hard filter: above 200 SMA | **required** | Phoenix |
| Hard filter: above 52w low | **≥ 50%** | Phoenix |
| Stage gate | **Stage 2 only** (default) | Phoenix graph |
| MA slope threshold | **0.3%** | Stage classifier |
| Buy score threshold | **≥ 70** | Phoenix → BUY |
| Watch score threshold | **≥ 50** | Phoenix → WATCH |
| Flat base max range | **15%** | Pattern |
| Flat base min/max bars | **20 / 120** | Pattern |
| VCP max contractions | **3** | Pattern |
| VCP min depth | **10%** | Pattern |
| VCP contraction ratio | **≤ 50%** of prior | Pattern |
| VCP lookback | **120** bars | Pattern |
| Flag pole min gain | **8%** | Pattern |
| Flag max retrace | **50%** | Pattern |
| Pullback proximity to MA | **2%** | Pattern |
| Extension daily warn / severe | **5% / 10%** (5d / 10d) | Extension guardrail |
| Extension weekly warn / severe | **5% / 10%** (1w / 4w) | Extension guardrail |
| Pivot chase invalid | **> 5%** above pivot | Minervini chase guard |
| Minervini entry score | **≥ 60** standard, **≥ 65** recovery | Minervini |
| Minervini trend pass count | **≥ 6/10** standard, **≥ 5/10** recovery/Elder | Minervini |
| Moglen RMV15 tight | **≤ 35** | Moglen |
| Moglen entry score | **≥ 55** | Moglen |
| Moglen super gap | **≥ 10%** gap | Moglen setup |
| Moglen earnings gap | **≥ 5%** gap | Moglen setup |
| Breitstein entry score | **≥ 60** standard, **≥ 65** recovery | Breitstein |
| Rangebound max range | **8%** over 20 bars | Breitstein |
| McIntosh leader tier A/B | **≥ 80 / ≥ 65** | McIntosh |
| McIntosh ADR penalty | **> 9%** | McIntosh |
| Elder pullback down weeks | **≥ 2 consecutive** in 8-week window | Elder |
| Elder weeks in GREEN max | **≤ 1** for first-green | Elder |
| Stine MA period | **150** days | Stine |
| Stine near 52w high | **≤ 25%** below high | Stine |
| Recovery drawdown | **≥ 8%** in 30d | Recovery regime |
| Recovery FTD gain | **≥ 1.5%** | Recovery regime |
| Recovery FTD vol mult | **≥ 1.10×** 30d pre-window baseline | Recovery regime |
| Recovery FTD window | **15** sessions | Recovery regime |
| Reclaim bounce off 30d low | **≥ 5%** | Recovery upgrade |
| PASS consensus triggers | **≥ 2** OR Minervini+Moglen | Fusion |
| Backtest eval window | **15** days (default) | Backtest |
| Backtest target | **+5%** from entry | Backtest |

---

## Global conventions

| ID | Rule |
|----|------|
| **GL-001** | `signal_date` = `as_of_date` for all agents. |
| **GL-002** | Phoenix uses **SMA** for structure (10/20/50/200). Elder uses **13 EMA** weekly/daily. Moglen regime uses **21 EMA** on index. |
| **GL-003** | Phoenix score excludes RSI, MACD, Bollinger, Stochastics. Elder impulse uses EMA+MACD histogram internally. |
| **GL-004** | Strategy profile `blend` runs all six: minervini, moglen, breitstein, mcintosh, elder, stine. |
| **GL-005** | Long-only backtests: bearish is rare; neutral = abstention. |
| **GL-006** | Recovery upgrade never sets Phoenix to BUY — only WATCH. |

---

# Part 1 — Phoenix Agent

**Pipeline order:** fetch → hard filters → stage → patterns → entry → risk → score → report  
**Source:** `agents/phoenix/graph.py`

---

### PX-001 — Hard filter: 200-day SMA

| | |
|---|---|
| **Category** | phoenix · gate · fail-fast |
| **Inputs** | `price`, `sma200` |
| **Logic** | IF `above_200dma_required` AND (`sma200` is null OR `price <= sma200`) → **FAIL** → signal **AVOID**, stop pipeline |
| **Thresholds** | Must be strictly **above** SMA200 |
| **Output** | `hard_filter_passed=false`, `hard_filter_reason` |
| **Source** | `agents/phoenix/filters.py` |

---

### PX-002 — Hard filter: 52-week low distance

| | |
|---|---|
| **Category** | phoenix · gate · fail-fast |
| **Inputs** | `price`, `low_52w` |
| **Logic** | IF `(price - low_52w) / low_52w < 0.50` → **FAIL** → **AVOID** |
| **Thresholds** | **≥ 50%** above 52-week low |
| **Output** | `hard_filter_passed=false` |
| **Source** | `agents/phoenix/filters.py` |

---

### PX-003 — Stage gate (default)

| | |
|---|---|
| **Category** | phoenix · gate |
| **Inputs** | Weinstein stage (1–4) |
| **Logic** | IF `stage2_only=true` AND `stage != 2` → early exit (WATCH/AVOID path) |
| **Stage score pts** | Stage 2=10, 1=3, 3=2, 4=0 |
| **Source** | `agents/phoenix/stage_classifier.py`, `graph.py` |

---

### PX-004 — Composite score: volume (max 40 raw → 40% weight)

| | |
|---|---|
| **Category** | phoenix · scoring |
| **Inputs** | Daily OHLCV, `vol_avg_20` |
| **Sub-rules** | |
| PX-004a | **Vol trend (0–15):** `avg_vol(last 10 bars) / avg_vol(prior 10 bars) - 1`, capped at 1.0, × 15 |
| PX-004b | **Breakout vol (0–15):** `last_vol / vol_avg_20`, linear to **2.0×** = full 15 pts |
| PX-004c | **Base dry-up (0–10):** In last ~40 bar base, if `avg_vol(last 10 of base) < avg_vol(first 10 of base)`: `(1 - ratio) × 10` |
| **Output** | `breakdown.volume`, sub-keys `_vol_trend`, `_breakout_vol`, `_base_dryup` |
| **Source** | `agents/phoenix/scoring.py` |

---

### PX-005 — Composite score: structure (max 30 raw → 30% weight)

| | |
|---|---|
| **Sub-rules** | |
| PX-005a | **Above 200 DMA:** 10 pts if price > SMA200, else 0 |
| PX-005b | **MA alignment:** 8 pts if price > SMA20 > SMA50 > SMA200 |
| PX-005c | **MA slopes:** +2 each if SMA20/SMA50/SMA200 rising; +1 if SMA10 rising (max 7) |
| PX-005d | **Proximity to SMA20:** 5 pts if ≤5% away; 3 pts if ≤10%; 1 pt if ≤15% |
| **Source** | `agents/phoenix/scoring.py` |

---

### PX-006 — Composite score: pattern (max 20 raw → 20% weight)

| | |
|---|---|
| **Sub-rules** | |
| PX-006a | **Confirmed:** 12 pts if pattern confirmed (price + volume breakout) |
| PX-006b | **Confidence:** `pattern.confidence × 5` (0–5) |
| PX-006c | **Recency:** 3 pts if confidence ≥ 0.5; else 1 pt if any pattern |
| **Source** | `agents/phoenix/scoring.py` |

---

### PX-007 — Signal mapping from score

| | |
|---|---|
| **Logic** | IF score **≥ 70** → **BUY** · IF score **≥ 50** → **WATCH** · ELSE → **AVOID** |
| **Source** | `agents/phoenix/scoring.py`, `config.py` |

---

### PX-008 — Extension / chase guardrail (informational)

| | |
|---|---|
| **Category** | phoenix · risk · does not change BUY/WATCH/AVOID |
| **Metrics computed** | 1d/5d/10d % change; 1w/4w weekly % change; % above SMA20/50; % from pivot |
| **Flags** | `daily_up_5pct_5d` if 5d ≥ 5%; `daily_up_10pct_10d` if 10d ≥ 10%; `weekly_up_5pct_1w`; `weekly_up_10pct_4w`; `extended_above_sma20` if >10%; `extended_above_sma50` if >15%; `extended_from_pivot` if >5% |
| **Severity scoring** | +2 if 10d ≥ 10% or 4w ≥ 10%; +1 if 5d ≥ 5% or 1w ≥ 5% or pivot > 8% |
| **Chase risk** | severity **≥ 3** → elevated · **≥ 1** → moderate · else low |
| **Source** | `agents/phoenix/extension.py` |

---

### PX-009 — Risk & position sizing

| | |
|---|---|
| **Stop** | LOC (low of consolidation) − **0.1%** buffer |
| **Targets** | T1 = entry + 1× base height; T2 = entry + 1.5× base height |
| **Capital risk** | **1%** of account per trade (position sizing hint) |
| **Source** | `agents/phoenix/config.py`, `risk.py` |

---

# Part 2 — Pattern detection rules

**Selection:** Run all detectors → pick highest **confidence** → tie-break by **priority** (lower number wins).  
**Source:** `agents/phoenix/patterns/__init__.py`

| Priority | Pattern | Rule ID prefix |
|----------|---------|----------------|
| 1 | VCP | PAT-VCP |
| 2 | Darvas Box | PAT-DAR |
| 3 | Flat Base | PAT-FB |
| 4 | Tight Flag | PAT-TF |
| 5 | Shakeout | PAT-SO |
| 6 | Pullback MA10/20 | PAT-PB |
| 7 | Pocket Pivot | PAT-PP |
| 8 | Buyable Gap-Up | PAT-BGU |

---

### PAT-VCP — Volatility Contraction Pattern

| | |
|---|---|
| **Inputs** | Daily bars, `vol_avg_20`, PhoenixSettings |
| **Logic** | |
| 1 | Find swing high peak within **120** bar lookback; need **≥ 30** bars history |
| 2 | Need **≥ 10** bars after peak |
| 3 | Find up to **3** contraction cycles: each trough **≥ 10%** depth from reference high |
| 4 | Each contraction must tighten: depth and range **< 50%** of prior contraction |
| 5 | Pivot = prior recovery high (or peak if only one contraction) |
| 6 | **Confirmed** IF `close > pivot` AND `volume ≥ 2.0× vol_avg_20` |
| **Confidence** | Contractions/3 × 0.4 + volume-decline quality × 0.3 + recency × 0.3 |
| **Output** | `pattern_name=VCP`, `confirmed`, `pivot_price`, `vcp_contractions`, `confidence` |
| **Source** | `agents/phoenix/patterns/vcp.py` |

---

### PAT-DAR — Darvas Box

| | |
|---|---|
| **Logic** | |
| 1 | Lookback up to **120** bars; need **≥ 13** bars minimum context |
| 2 | Prior advance: high in first third of window **≥ 8%** above low in that third |
| 3 | Box length **3–40** bars; depth **1–15%** (top − bottom close) / top |
| 4 | No new high during box interior (0.2% wick tolerance) |
| 5 | **Confirmed** IF `close > box_top` AND `volume ≥ max(1.5× box_avg_vol, 1.2× vol_avg_20)` |
| 6 | Skip if extended **> 5%** above box top without confirmation |
| **Source** | `agents/phoenix/patterns/darvas_box.py` |

---

### PAT-FB — Flat Base

| | |
|---|---|
| **Logic** | Sideways base **20–120** bars; high-low range **< 15%**; volume contracting (< 75% of average = dry-up signal) |
| **Source** | `agents/phoenix/patterns/flat_base.py`, `config.py` |

---

### PAT-TF — Tight Flag

| | |
|---|---|
| **Logic** | Flagpole gain **≥ 8%** within **15** bars; flag retrace **≤ 50%** of pole; flag body **≤ 20** bars; volume dry-up in flag |
| **Source** | `agents/phoenix/patterns/tight_flag.py`, `config.py` |

---

### PAT-SO — Shakeout

| | |
|---|---|
| **Logic** | False breakdown below support (SMA20 context); dip resolves within **3** bars; scan last **10** bars |
| **Source** | `agents/phoenix/patterns/shakeout.py` |

---

### PAT-PB — Pullback to MA10/MA20

| | |
|---|---|
| **Logic** | Price within **2%** of SMA10 or SMA20; prior breakout within last **20** bars |
| **Source** | `agents/phoenix/patterns/pullback.py` |

---

### PAT-PP — Pocket Pivot

| | |
|---|---|
| **Logic** | |
| 1 | Signal bar: **close > open** (up-day) |
| 2 | Signal bar volume **>** maximum down-day volume in prior **10** sessions |
| 3 | Primary pattern: also prefer volume **≥ 1.2× vol_avg_20** for full confidence (0.72 vs 0.58) |
| **Supplemental** | Same logic via `detect_pocket_pivot()` — used even when not primary pattern |
| **Source** | `agents/phoenix/patterns/pocket_pivot.py` |

---

### PAT-BGU — Buyable Gap-Up

| | |
|---|---|
| **Logic** | |
| 1 | Gap **≥ 3%**: `(open - prior_close) / prior_close` |
| 2 | Volume **≥ 2.0× vol_avg_20** |
| 3 | Close in **upper half** of bar: `(close - low) / (high - low) ≥ 0.5` |
| **Source** | `agents/phoenix/patterns/gap_up.py` |

---

### PAT-SUP — Supplemental parallel detectors

Attached after primary pattern via `attach_supplemental_patterns()`.

| ID | Detector | Confirmed when |
|----|----------|----------------|
| SUP-PP | Pocket pivot | PAT-PP rules on signal bar |
| SUP-BGU | Buyable gap-up | PAT-BGU rules |
| SUP-TD9 | TD Sequential | See PAT-TD9 |
| SUP-MCC | McClellan | See PAT-MCC |

**Source:** `agents/technical/supplemental_patterns.py`

---

### PAT-TD9 — TD Sequential buy setup

| | |
|---|---|
| **Logic** | |
| 1 | **9** consecutive closes **<** close[4] (bearish TD count) in recent history |
| 2 | Signal bar: close **>** close[4] (bullish flip) |
| **Output** | `{ confirmed, bearish_count, bullish_flip }` |
| **Source** | `agents/strategies/common/td_sequential.py` |

---

### PAT-MCC — McClellan oscillator proxy

| | |
|---|---|
| **Logic** | |
| 1 | Net advance each day: +1 if close up, −1 if close down |
| 2 | Fast = EMA(**19**) of net; Slow = EMA(**39**) of net |
| 3 | Oscillator = Fast − Slow |
| 4 | **supportive** IF oscillator > prior oscillator OR oscillator > 0 |
| **Requires** | **≥ 45** index bars |
| **Source** | `agents/strategies/common/mcclellan.py` |

---

# Part 3 — Trader strategy rules

Each strategy returns `StrategySignal`. Common fields: `regime_ok`, `setup_detected`, `setup_type`, `entry_trigger`, `score`, `signal`, `subscores`, `disqualifiers`.

**Registry:** `agents/strategies/common/registry.py`

---

## 3.1 Minervini (SEPA)

**Source:** `agents/strategies/minervini/`

### STR-MIN-001 — Trend template (10 checks)

| Check ID | Condition | Pass when |
|----------|-----------|-----------|
| MIN-T01 | price_above_150sma | price > SMA(150) |
| MIN-T02 | price_above_200sma | price > SMA(200) |
| MIN-T03 | sma150_above_200sma | SMA150 > SMA200 |
| MIN-T04 | sma200_rising | SMA200 now > SMA200 21 bars ago |
| MIN-T05 | sma50_above_150_200 | SMA50 > SMA150 AND SMA50 > SMA200 |
| MIN-T06 | price_above_50sma | price > SMA50 |
| MIN-T07 | pct_above_52w_low_30 | **≥ 30%** above 52w low |
| MIN-T08 | within_25pct_of_52w_high | **≤ 25%** below 52w high |
| MIN-T09 | rs_rank_70_plus | RS rank vs SPY (63d) **≥ 70** |
| MIN-T10 | eps_growth_recent | EPS QoQ > 0 OR EPS YoY > 0 (or growth subscore ≥ 60) |
| MIN-T11 | stage_2_confirmed | Phoenix stage == 2 (separate flag) |

**pass_count** = count of MIN-T01..MIN-T10 (excludes stage flag).  
**score_pct** = pass_count / 10 × 100.

---

### STR-MIN-002 — VCP quality score

| | |
|---|---|
| **Logic** | IF no pattern → score 0, no setup |
| | Base = `pattern.confidence × 60` |
| | IF VCP: + **10** per contraction (max 3) |
| | IF Flat Base or Tight Flag: + **15** |
| | IF confirmed: + **10** |
| | IF volume_confirmed: + **10** |
| | Cap at **100** |
| **setup_detected** | true if any qualifying pattern |
| **Source** | `agents/strategies/minervini/vcp_quality.py` |

---

### STR-MIN-003 — Chase guard

| | |
|---|---|
| **Logic** | IF `pct_from_pivot > 5%` → `invalid_if_chasing = true` |
| **Penalty** | elevated chase → **35**; moderate → **15**; extended pivot fallback → **20** |
| **Source** | `agents/strategies/minervini/chase_guard.py` |

---

### STR-MIN-004 — Composite score & entry

| | |
|---|---|
| **Weights** | trend_template **35%** + vcp_quality **35%** + catalyst **20%** + (100 − chase_penalty) **10%** |
| **Disqualifiers** | Not Stage 2 (unless recovery WATCH or Elder weekly GREEN); chasing; pass_count < min |
| **pass_count min** | **6/10** standard · **5/10** if recovery WATCH or Elder weekly GREEN |
| **entry_trigger standard** | setup_detected AND stage_2 AND NOT chasing AND score **≥ 60** |
| **entry_trigger recovery** | setup_detected AND NOT chasing AND score **≥ 65** (Stage 2 waived) |
| **signal bullish** | score **≥ 70** standard / **≥ 75** recovery AND no disqualifiers |
| **Source** | `agents/strategies/minervini/service.py` |

---

## 3.2 Moglen (regime-first momentum)

**Source:** `agents/strategies/moglen/`

### STR-MOG-001 — Market regime

| | |
|---|---|
| **Index** | SPY (default) |
| **regime_ok** | price **>** EMA(**21**) AND EMA21 **rising** (now > 5 bars ago) |
| **aggression_score** | If regime_ok: base **55** + up to **15** if trend grid ≥3 up + **15** if all up + **10** if EMA21 rising; else max(10, grid_ratio × 40) |
| **Requires** | **≥ 25** index bars |
| **Source** | `agents/strategies/common/market_regime.py` |

---

### STR-MOG-002 — Effective regime (relaxed)

**effective_regime_ok** = `regime_ok` OR any of:

- Phoenix signal **WATCH** AND `phoenix_entry_mode == recovery_upgrade`
- Elder `weekly_impulse == GREEN` AND `price_above_weekly_ema13`
- Phoenix signal **WATCH** AND `phoenix_entry_mode == weekly_impulse`

---

### STR-MOG-003 — RMV tightness

| | |
|---|---|
| **RMV15** | Relative measure of volatility over 15 bars (0=tight, 100=expanded) |
| **tight_right_side** | RMV15 **≤ 35** |
| **Source** | `agents/strategies/moglen/rmv.py` |

---

### STR-MOG-004 — Setup pack classification

| Condition | setup_type |
|-----------|------------|
| gap **≥ 10%** | super_gap |
| gap **≥ 5%** | earnings_gap_up |
| VCP confirmed | vcp_base_breakout |
| Flat Base | range_breakout |
| Tight Flag | range_breakout |
| Shakeout / Pullback | reversal_mean_reversion |
| history < 150 bars + pattern | ipo_base |
| else | none |

**setup_detected** = setup_type ≠ none

**Source:** `agents/strategies/moglen/setup_pack.py`

---

### STR-MOG-005 — Score & entry

| | |
|---|---|
| **Score** | aggression × **0.40** + rmv_tight × **0.25** + phoenix_score × **0.35**; × **0.65** if not regime_ok and not recovery |
| **entry_trigger** | effective_regime_ok AND setup_detected AND (tight_right_side OR setup starts with gap) AND score **≥ 55** |
| **signal bullish** | score **≥ 65** AND effective_regime_ok AND setup_detected |
| **Source** | `agents/strategies/moglen/service.py` |

---

## 3.3 Breitstein (VWAP execution)

**Source:** `agents/strategies/breitstein/`

### STR-BRE-001 — VWAP context

| | |
|---|---|
| **VWAP proxy** | 20-day daily VWAP proxy on available bars |
| **above_vwap** | close > VWAP proxy |
| **steadily_below_vwap** | **≥ 4** of last 5 sessions closed below their rolling VWAP |
| **Requires** | **≥ 20** bars |
| **Source** | `agents/strategies/breitstein/vwap_context.py` |

---

### STR-BRE-002 — Trend character

| | |
|---|---|
| **rangebound** | 20-bar high-low range **≤ 8%** of midpoint |
| **character** | IF rangebound → rangebound; ELIF avg 5d slope ≥ **2.5%** → capitulatory (if ADR ≥ 5) or trending; else steady |
| **Requires** | **≥ 25** bars |
| **Source** | `agents/strategies/breitstein/trend_character.py` |

---

### STR-BRE-003 — Score & entry

| | |
|---|---|
| **Score** | above_vwap_persistence × **0.35** + trend_alignment × **0.35** + capitulation_reversal × **0.20** − rangebound_penalty × **0.10** |
| **Disqualifiers** | rangebound; steadily below VWAP without capitulation |
| **entry_trigger standard** | Phoenix **BUY** AND above_vwap AND NOT rangebound AND score **≥ 60** |
| **entry_trigger recovery** | Phoenix recovery **WATCH** AND above_vwap AND NOT rangebound AND score **≥ 65** |
| **signal bullish** | entry_trigger true |
| **Source** | `agents/strategies/breitstein/service.py` |

---

## 3.4 McIntosh (concentration)

**Source:** `agents/strategies/mcintosh/`

### STR-MCI-001 — Leader rank score

| Component | Weight / rule |
|-----------|---------------|
| Phoenix score | × **0.45** |
| RS rank vs SPY | × **0.40** |
| Stage 2 | **+10** |
| EMA6 > EMA20 | **+5** |
| ADR 4–7% | **+5** |
| ADR > 9% | **−10** |

**Tier:** A if **≥ 80** · B if **≥ 65** · else C

**Source:** `agents/strategies/mcintosh/leader_rank.py`

---

### STR-MCI-002 — Position tiers

| leader_rank_score | starter% | pyramid% | max% | tier |
|-------------------|----------|----------|------|------|
| ≥ 80 + entry_trigger | 5.0 | 12.0 | 15.0 | full |
| ≥ 65 | 4.0 | 10.0 | 12.0 | starter |
| ≥ 50 | 3.0 | 8.0 | 10.0 | starter |
| else | 0 | 0 | 0 | none |

**Precondition:** phoenix_signal ∈ {BUY, WATCH} AND market_regime_ok (or recovery WATCH satisfies regime)

**pyramid_permission:** rank ≥ 65 AND phoenix_signal == BUY

**Source:** `agents/strategies/mcintosh/position_tiers.py`, `service.py`

---

### STR-MCI-003 — Entry

| | |
|---|---|
| **entry_trigger** | position_tier ≠ none AND (Phoenix BUY OR recovery WATCH) |
| **signal bullish** | score **≥ 75** AND entry_trigger |
| **Weak tape** | score × **0.5** if not regime_ok |
| **Source** | `agents/strategies/mcintosh/service.py` |

---

## 3.5 Elder (impulse system)

**Source:** `agents/strategies/elder/impulse.py`, `service.py`

### STR-EL-001 — Impulse color (weekly & daily)

| Color | Rule |
|-------|------|
| **GREEN** | EMA(**13**) rising AND MACD histogram rising |
| **RED** | EMA13 falling AND MACD histogram falling |
| **BLUE** | Mixed (one rising, one falling) |

**Requires:** **≥ 15** closes for weekly evaluation; **≥ 30** daily bars minimum for strategy.

---

### STR-EL-002 — Pullback detection

| | |
|---|---|
| **post_pullback** | **≥ 2** consecutive down weeks (close < prior week close) in **8** weeks before eval week |
| **Down week** | weekly close < prior weekly close |

---

### STR-EL-003 — First green after pullback

All must be true for `first_green_after_pullback`:

| Step | Rule |
|------|------|
| EL-3a | Eval week has **close > open** (green candle) |
| EL-3b | post_pullback == true |
| EL-3c | Eval week is the **only** green candle since recovery_start (first green in leg) |
| EL-3d | Weekly impulse **flip**: prior week ≠ GREEN, eval week == GREEN |
| EL-3e | `weeks_in_weekly_green` **≤ 1** |
| EL-3f | **Partial week handling:** IF signal Mon–Thu in open ISO week → eval **prior completed week** (`signal_week_partial=true`) |

---

### STR-EL-004 — Entry trigger

```
entry_trigger =
    first_green_after_pullback
    AND price_above_weekly_ema13   (daily close > weekly EMA13)
    AND daily_impulse != RED
```

---

### STR-EL-005 — Score components

| Component | Points |
|-----------|--------|
| Base | 20 |
| first_green_after_pullback | +45 (elif green weekly +15, blue +5) |
| price_above_ema13 | +10 |
| rs_line_new_high AND first_green | +15 |
| daily not RED | +5 |
| Cap | 100 |

---

### STR-EL-006 — Position size hint

| daily_impulse | position_size_hint |
|---------------|-------------------|
| GREEN | 1.0 |
| BLUE | 0.75 |
| RED (entry still valid) | 0.5 |

---

### STR-EL-007 — Disqualifiers

- Weekly RED → no new longs
- GREEN but not first_green → late entry warning
- first_green but below weekly 13-EMA
- weeks_in_weekly_green > 1 → sustained green, not first flip

---

### STR-EL-008 — RS line new high

Stock/SPY price ratio at new high vs SPY over available history.  
**Source:** `agents/strategies/common/features.py` → `compute_rs_line_new_high()`

---

## 3.6 Stine (30-week superstock)

**Source:** `agents/strategies/stine/service.py`

### STR-STN-001 — Setup gate

| Check | Rule |
|-------|------|
| above_30w_ma | price > SMA(**150**) |
| ma_rising | SMA150 now > SMA150 **20** bars ago |
| near_52w_high | distance from 52w high **≤ 25%** |
| setup | above_30w_ma AND ma_rising |

---

### STR-STN-002 — Entry trigger

```
entry_trigger =
    setup
    AND near_52w_high
    AND (elder weekly_impulse == GREEN OR phoenix signal in {BUY, WATCH})
```

**signal bullish** = entry_trigger  
**regime_ok** = above MA AND rising MA  
**stop:** 30w MA level, max risk **7%**

---

# Part 4 — Recovery & entry pathways

---

## 4.1 Recovery regime (market-level)

**Source:** `agents/strategies/common/recovery_regime.py`  
**Trigger:** Only when Phoenix is **AVOID** due to hard filter failure.

### REC-MKT-001 — Post-correction recovery

**is_recovery = true** only if ALL:

| ID | Rule |
|----|------|
| REC-1 | Max peak-to-trough drawdown in last **30** sessions **≥ 8%** |
| REC-2 | Follow-through day in last **15** sessions: daily gain **≥ 1.5%** AND volume **≥ 1.10×** 30-day baseline measured **before** the FTD window |
| REC-3 | FTD still valid: no close below FTD-day low since FTD |
| REC-4 | No new **20-day** low in last **5** sessions |

McClellan logged as diagnostic when not supportive — **not** a hard gate.

---

## 4.2 Recovery reclaim (ticker-level)

**Source:** `agents/technical/recovery_upgrade.py`

### REC-TKR-001 — Reclaim gate

**passes = true** only if ALL:

| ID | Rule |
|----|------|
| RCL-1 | Price **≥ 5%** above **30-day** low |
| RCL-2 | No new 20-day low in last **5** sessions |
| RCL-3 | Above EMA10 OR reclaimed EMA10 within last **5** sessions |
| RCL-4 | At least one **up-day** in last **5** with volume **≥ 0.60×** 90-day pre-drawdown baseline (or insufficient history → pass) |

**If** market REC-MKT-001 AND ticker RCL-001 → Phoenix **AVOID → WATCH**, `phoenix_entry_mode = recovery_upgrade`

---

## 4.3 Entry pathways

**Source:** `agents/technical/entry_pathways.py`

Upgrades **AVOID → WATCH** only (never BUY). Sets `phoenix_entry_paths[]`.

| Pathway ID | Mode | Trigger | Upgrades AVOID? |
|------------|------|---------|-----------------|
| PATH-01 | recovery_upgrade | Already set upstream | — |
| PATH-02 | weekly_impulse | first_green + above weekly EMA13 + daily ≠ RED (OR rs_new_high + first_green) | Yes |
| PATH-03 | darvas_breakout | Primary Darvas Box confirmed | Yes |
| PATH-04 | pocket_pivot | Primary or supplemental pocket pivot confirmed | Yes |
| PATH-05 | buyable_gap_up | Primary or supplemental BGU confirmed | Yes |
| PATH-06 | rs_line_new_high | Tag only when RS new high fires | No upgrade alone |
| PATH-07 | td9_setup | TD9 buy setup confirmed | Tag only |

---

# Part 5 — Fusion & final signal

**Source:** `agents/strategies/fusion.py`, `agents/technical/fusion.py`

---

### FUS-001 — Strategy meta-signals

| Field | Rule |
|-------|------|
| high_conviction_swing | minervini.entry_trigger AND moglen.regime_ok AND minervini.score ≥ **65** |
| gap_continuation | moglen setup_type ∈ {earnings_gap_up, super_gap} AND setup_detected |
| consensus_entry_triggers | count(strategies where entry_trigger) |
| blend_score | average(strategy scores) |
| blend_signal | **bullish** if triggers ≥ **3** AND high_conviction_swing; **neutral** if triggers ≥ **2**; else **bearish** |

---

### FUS-002 — PASS enrichment gate (live)

**pass_enrichment = true** IF ALL:

| # | Condition |
|---|-----------|
| 1 | phoenix.hard_filter_passed |
| 2 | phoenix.signal ∈ {BUY, WATCH} |
| 3 | consensus_entry_triggers **≥ 2** OR (minervini.entry_trigger AND moglen.regime_ok) |
| 4 | blend_signal ≠ bearish OR (minervini.entry_trigger AND moglen.regime_ok) |

---

### FUS-003 — Resilience score (0–100)

| Component | Weight |
|-----------|--------|
| min(100, phoenix_score + 10 if VCP confirmed) | **30%** |
| minervini trend pass_count / 10 × 100 | **20%** |
| moglen: (100 − RMV15) × 0.7 + regime × 0.3 | **15%** |
| mcintosh fastest_horse_rank | **20%** |
| extension: 0 if elevated, 50 if moderate, 100 if low | **15%** |

---

### FUS-004 — Live technical signal

| Condition | technical_signal |
|-----------|------------------|
| NOT hard_filter_passed | bearish |
| phoenix AVOID | bearish |
| pass_enrichment | **bullish** |
| phoenix WATCH OR blend neutral | neutral |
| else | bearish |

**technical_score** = phoenix_score × **0.4** + resilience × **0.6**

---

# Part 6 — Backtest signal profiles

**Source:** `agents/technical/backtest_signal.py`

| Profile | bullish when | bearish when |
|---------|--------------|--------------|
| enrichment_strict | Same as FUS-004 live | Same as FUS-004 |
| phoenix_buy_only | Phoenix BUY | Phoenix AVOID |
| phoenix_watch_bull | Phoenix BUY or WATCH | Phoenix AVOID |
| phoenix_recall | Phoenix BUY or WATCH | never (AVOID → neutral) |
| technical_recall | See BT-001 | never (→ neutral) |

---

### BT-001 — technical_recall (full stack)

Returns **bullish** if ANY:

1. fusion.pass_enrichment
2. phoenix_entry_mode ∈ {recovery_upgrade, weekly_impulse, darvas_breakout, pocket_pivot, buyable_gap_up, td9_setup}
3. phoenix_entry_paths contains weekly_impulse, recovery_upgrade, or rs_line_new_high
4. Phoenix signal BUY or WATCH
5. elder rs_line_new_high AND first_green_after_pullback
6. supplemental pocket_pivot / buyable_gap_up / td9 confirmed
7. primary pattern ∈ {Darvas Box, Pocket Pivot, Buyable Gap-Up}
8. strategy oracle: any entry_trigger (Elder always counts; others need regime_ok OR elder first_green)

Else → **neutral**

---

### BT-002 — Target-hit labeling (confusion matrix)

| Bucket | Definition (long-only) |
|--------|------------------------|
| TP | directional bullish AND +5% target hit within eval_days |
| FP | directional bullish AND target missed |
| FN | target hit but signal neutral |
| TN | bearish AND target missed |

Default **eval_days = 15**.  
**Source:** `agents/orchestrator/backtest_phoenix.py`, `core/evaluation/technical_confusion.py`

---

# Part 7 — Implementation checklist (for porters)

Use this checklist to replicate the stack in another system:

- [ ] **Data:** Daily OHLCV + SPY benchmark; weekly resample for Elder
- [ ] **Phoenix:** PX-001..PX-009 in order; fail-fast on PX-001/002
- [ ] **Patterns:** PAT-VCP through PAT-BGU; priority tie-break
- [ ] **Supplemental:** SUP-PP, SUP-BGU, PAT-TD9, PAT-MCC
- [ ] **Recovery:** REC-MKT-001 then REC-TKR-001 before strategies
- [ ] **Strategies:** STR-MIN through STR-STN; profile `blend` = all six
- [ ] **Pathways:** PATH-01..07 after strategies
- [ ] **Fusion:** FUS-001..004
- [ ] **Backtest:** Choose profile; apply BT-001 + BT-002

---

# Part 8 — Source file index

| Area | Path |
|------|------|
| Phoenix graph | `agents/phoenix/graph.py` |
| Phoenix config (all defaults) | `agents/phoenix/config.py` |
| Hard filters | `agents/phoenix/filters.py` |
| Scoring | `agents/phoenix/scoring.py` |
| Extension | `agents/phoenix/extension.py` |
| Patterns | `agents/phoenix/patterns/` |
| Unified technical agent | `agents/technical/service.py` |
| Entry pathways | `agents/technical/entry_pathways.py` |
| Recovery upgrade | `agents/technical/recovery_upgrade.py` |
| Supplemental patterns | `agents/technical/supplemental_patterns.py` |
| Technical fusion | `agents/technical/fusion.py` |
| Backtest signals | `agents/technical/backtest_signal.py` |
| Strategy registry | `agents/strategies/common/registry.py` |
| Minervini | `agents/strategies/minervini/` |
| Moglen | `agents/strategies/moglen/` |
| Breitstein | `agents/strategies/breitstein/` |
| McIntosh | `agents/strategies/mcintosh/` |
| Elder | `agents/strategies/elder/` |
| Stine | `agents/strategies/stine/` |
| Recovery regime | `agents/strategies/common/recovery_regime.py` |
| McClellan | `agents/strategies/common/mcclellan.py` |
| TD Sequential | `agents/strategies/common/td_sequential.py` |
| Shared features | `agents/strategies/common/features.py` |
| Strategy meta-fusion | `agents/strategies/fusion.py` |
| Tests | `tests/test_sprint_patterns.py`, `tests/test_backtest_signal.py` |

---

*Rule scaffold v1 · MyTradingSpace · Share freely with implementation partners*
