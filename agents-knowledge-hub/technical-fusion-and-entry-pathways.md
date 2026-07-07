# Technical Fusion & Entry Pathways

## Technical fusion

**File:** `agents/technical/fusion.py`

Combines Phoenix output + strategy layers into a single `TechnicalFusion` object that drives the live `technical_signal`.

---

## PASS enrichment gate

Live trading only marks a ticker **bullish** when `pass_enrichment=True`.

All of the following must hold:

| # | Condition |
|---|-----------|
| 1 | `hard_filter_passed` |
| 2 | Phoenix signal is BUY or WATCH |
| 3 | Strategy consensus: **≥ 2 entry triggers** OR **Minervini trigger + Moglen regime** |
| 4 | Blend signal ≠ bearish (unless Minervini+Moglen alt pass) |

`pass_reason` explains why the gate opened or closed.

---

## Resilience score (0–100)

Weighted blend of Phoenix + strategy quality + extension:

| Component | Weight | Source |
|-----------|--------|--------|
| Phoenix score (+ VCP bonus) | 30% | Phoenix score; +10 if confirmed VCP |
| Minervini trend template | 20% | pass_count / 10 |
| Moglen RMV tightness + regime | 15% | 100 − RMV15, regime bonus |
| McIntosh leader rank | 20% | fastest_horse_rank |
| Extension / chase | 15% | 0 if elevated, 50 if moderate, 100 if low |

---

## Live signal derivation

**Function:** `derive_technical_signal(phoenix, fusion)`

| Condition | Signal |
|-----------|--------|
| Hard filters failed | bearish |
| Phoenix AVOID | bearish |
| PASS enrichment | bullish |
| Phoenix WATCH or blend neutral | neutral |
| Otherwise | bearish |

**Confidence:** high if PASS + resilience ≥ 70; medium if PASS or Phoenix BUY; else low.

**Final score:** 40% Phoenix + 60% resilience.

---

## Entry pathways

**File:** `agents/technical/entry_pathways.py`

Alternate entry paths beyond standard Phoenix trend continuation. Tags provenance on `phoenix_result` and can upgrade **AVOID → WATCH** (never to BUY).

### Pathway modes (`phoenix_entry_mode`)

| Mode | Trigger |
|------|---------|
| `standard` | Default Phoenix output |
| `recovery_upgrade` | Post-correction reclaim (see below) |
| `weekly_impulse` | Elder first green after pullback |
| `darvas_breakout` | Confirmed Darvas Box pattern |
| `pocket_pivot` | Pocket pivot volume signal |
| `buyable_gap_up` | BGU confirmed |
| `td9_setup` | TD Sequential buy setup (tag only, no AVOID upgrade) |

`phoenix_entry_paths` lists all active paths for audit.

---

### Weekly impulse pathway

Fires when Elder subscores show:

- `first_green_after_pullback = True`
- `price_above_weekly_ema13 = True`
- Daily impulse ≠ RED

OR: `rs_line_new_high` + `first_green_after_pullback`

Upgrades AVOID → WATCH with note in `warnings`.

---

### Pattern pathways

Confirmed primary patterns map to paths:

- Darvas Box → `darvas_breakout`
- Pocket Pivot → `pocket_pivot`
- Buyable Gap-Up → `buyable_gap_up`

Supplemental pocket pivot / BGU can also fire independently.

---

## Recovery upgrade

**File:** `agents/technical/recovery_upgrade.py`

Sits **outside** Phoenix. Upgrades AVOID → WATCH when broad market is recovering and the individual ticker is reclaiming structure.

**Never upgrades to BUY** — BUY means full trend continuation in Phoenix semantics.

### Recovery regime (market-level)

**File:** `agents/strategies/common/recovery_regime.py`

Post-correction recovery requires **all** of:

1. Max drawdown ≥ 8% in last 30 index sessions
2. Follow-through day in last 15 sessions: close up ≥ 1.5% on volume ≥ 1.10× 30d pre-window baseline
3. FTD still valid (no close below FTD-day low since)
4. No new 20-day low in last 5 sessions

McClellan breadth is diagnostic (not a hard gate) but logged when not supportive.

### Ticker reclaim gate (all must hold)

| Rule | Threshold |
|------|-----------|
| Bounce off 30d low | ≥ 5% |
| Medium-term momentum | Price > price 7 sessions ago |
| Downtrend break | No new 20d low in last 5 sessions |
| EMA10 | Above EMA10 OR reclaimed within 5 sessions |
| Volume confirmation | Up-day in last 5 with vol ≥ 1.2× 90d pre-bounce baseline |

Sets `phoenix_entry_mode = "recovery_upgrade"`.

Downstream strategies (Minervini, Moglen, Breitstein, McIntosh) have recovery-aware branches that accept recovery WATCH as an alternate gateway.

---

## Backtest signal profiles

**File:** `agents/technical/backtest_signal.py`

Maps Phoenix + fusion + layers to bullish/bearish/neutral for confusion matrix evaluation.

| Profile | Behavior |
|---------|----------|
| `enrichment_strict` | Same as live — `derive_technical_signal()` |
| `phoenix_buy_only` | BUY → bullish, AVOID → bearish, WATCH → neutral |
| `phoenix_watch_bull` | BUY/WATCH → bullish, AVOID → bearish |
| `phoenix_recall` | BUY/WATCH → bullish, AVOID → neutral (max recall, no bearish FN) |
| `technical_recall` | Full stack recall — see below |

### `technical_recall` (primary backtest profile)

Returns **bullish** if any of:

- `fusion.pass_enrichment`
- Entry pathway mode active (recovery, weekly_impulse, darvas, pocket_pivot, BGU, td9)
- Path tags: weekly_impulse, recovery_upgrade, rs_line_new_high
- Phoenix BUY or WATCH
- Elder RS new high + first green after pullback
- Supplemental pocket pivot / BGU / TD9 confirmed
- Primary pattern in Darvas Box, Pocket Pivot, Buyable Gap-Up
- Strategy oracle: any `entry_trigger` with regime OK or Elder first green

Otherwise → **neutral** (long-only matrix; Phoenix AVOID does not count as bearish).

### Strategy oracle

**Function:** `_strategy_oracle_bullish(layers)`

True if any strategy has `entry_trigger=True`, with Elder always counting; other strategies require `regime_ok` or Elder first green.

---

## Technical agent output fields

| Field | Description |
|-------|-------------|
| `technical_signal` | bullish / bearish / neutral |
| `technical_score` | blended score |
| `technical_fusion` | full fusion dict |
| `pass_enrichment` | bool |
| `resilience_score` | 0–100 |
| `strategy_layers` | per-strategy StrategySignal dicts |
| `disqualifiers` | aggregated from Phoenix + strategies |
