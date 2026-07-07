# Trader Strategies

Six named strategy modules sit under `agents/strategies/`. Each consumes Phoenix output + OHLCV snapshots and returns a standardized `StrategySignal`.

**Registry:** `agents/strategies/common/registry.py`  
**Shared models:** `agents/strategies/common/models.py`  
**Shared features:** `agents/strategies/common/features.py` (EMA, SMA, RS line, resample to weekly)

---

## Strategy comparison

| Strategy | Trader | Primary focus | Entry trigger gist |
|----------|--------|---------------|-------------------|
| `minervini` | Mark Minervini | SEPA trend template + VCP | Stage 2 + VCP setup + score ≥ 60 (recovery: ≥ 65) |
| `moglen` | Richard Moglen | Regime-first momentum | Regime OK + setup pack + tight RMV + score ≥ 55 |
| `breitstein` | Lance Breitstein | VWAP execution quality | Phoenix BUY + above VWAP + not rangebound + score ≥ 60 |
| `mcintosh` | Steve McIntosh | Leader concentration | Phoenix BUY + leader rank tiers + market regime |
| `elder` | Alexander Elder | Weekly impulse flip | First green after pullback + above weekly 13-EMA + daily not RED |
| `stine` | Mark Stine | 30-week MA superstock | Above rising 150d MA + near 52w high + Elder green or Phoenix BUY/WATCH |

---

## Minervini (SEPA)

**Path:** `agents/strategies/minervini/`

### Sub-modules

| Module | Purpose |
|--------|---------|
| `trend_template.py` | 10-point trend template (Stage 2, RS, MA alignment, …) |
| `vcp_quality.py` | VCP pattern quality score from Phoenix pattern |
| `catalyst.py` | Fundamental catalyst boost (when `fund_result` available) |
| `chase_guard.py` | Pivot distance / extension penalty |

### Scoring weights

- Trend template: 35%
- VCP quality: 35%
- Catalyst: 20%
- Chase penalty inverse: 10%

### Entry trigger

**Standard:** VCP setup detected + Stage 2 confirmed + not chasing + score ≥ 60  
**Recovery WATCH:** score ≥ 65, Stage 2 waived if `phoenix_entry_mode == recovery_upgrade`  
**Elder green:** trend template pass threshold relaxed to 5/10 (from 6/10)

### Key subscores

`trend_template`, `trend_template_pass_count`, `vcp_quality`, `catalyst`, `chase_penalty`, `pivot_distance_pct`, `rs_rank`

---

## Moglen (regime-first momentum)

**Path:** `agents/strategies/moglen/`

### Sub-modules

| Module | Purpose |
|--------|---------|
| `regime_guard.py` | Market above rising 21 EMA |
| `rmv.py` | RMV15 — right-side volatility tightness |
| `setup_pack.py` | Classify gap / base / continuation setups |

### Effective regime

`regime_ok` OR any of:

- Phoenix `recovery_upgrade` WATCH
- Elder weekly GREEN + above weekly 13-EMA
- Phoenix `weekly_impulse` WATCH

### Entry trigger

`effective_regime_ok` + setup detected + (tight RMV OR gap setup) + score ≥ 55

### Key subscores

`market_aggression`, `rmv15`, `rmv_tight`, `setup_quality`, `gap_pct`

---

## Breitstein (execution state)

**Path:** `agents/strategies/breitstein/`

### Sub-modules

| Module | Purpose |
|--------|---------|
| `vwap_context.py` | Above/below VWAP persistence |
| `trend_character.py` | Trending vs rangebound vs capitulatory |

### Entry trigger

**Standard:** Phoenix BUY + above VWAP + not rangebound + score ≥ 60  
**Recovery:** Phoenix recovery WATCH + above VWAP + not rangebound + score ≥ 65

Disqualifiers: rangebound, steadily below VWAP without capitulation reversal.

### Key subscores

`above_vwap_persistence`, `trend_alignment`, `rangebound_penalty`, `capitulation_reversal`

---

## McIntosh (concentration overlay)

**Path:** `agents/strategies/mcintosh/`

### Sub-modules

| Module | Purpose |
|--------|---------|
| `leader_rank.py` | Fastest-horse / leader rank score |
| `position_tiers.py` | Starter / pyramid permission from rank + regime |

### Entry trigger

Position tier ≠ none AND (Phoenix BUY OR recovery WATCH)

Weak tape halves score. High ADR (>10%) → size-down disqualifier.

### Key subscores

`fastest_horse_rank`, `leader_tier`, `atr_extension_rank`, `starter_position_pct`, `pyramid_permission`

---

## Elder (impulse system)

**Path:** `agents/strategies/elder/`  
**Core logic:** `impulse.py`

### Impulse colors (weekly + daily)

Computed from 13-period EMA slope + MACD histogram slope:

| Color | Condition |
|-------|-----------|
| GREEN | EMA rising AND MACD hist rising |
| RED | EMA falling AND MACD hist falling |
| BLUE | Mixed (one rising, one falling) |

### First green after pullback (entry streamlining)

This is the **primary Elder entry concept** — not "any sustained weekly GREEN."

| Rule | Detail |
|------|--------|
| Pullback | ≥ 2 consecutive down weeks (close < prior close) in 8 weeks before signal week |
| First green | First weekly bar with close > open after pullback recovery leg |
| Flip | Prior week ≠ GREEN, signal week = GREEN, `weeks_in_weekly_green ≤ 1` |
| Partial weeks | Mon–Thu signals evaluate **last completed ISO week** (`signal_week_partial` flag) |
| Reclaim | Price above weekly 13-EMA |
| Daily filter | Daily impulse must not be RED |

### Entry trigger

```
first_green_after_pullback
AND price_above_weekly_ema13
AND daily != RED
```

### RS line leadership

**File:** `agents/strategies/common/features.py` → `compute_rs_line_new_high()`

Stock price / SPY price ratio at new high vs SPY — boosts score +15 when combined with first green.

### Position size hint

| Daily impulse | Size hint |
|---------------|-----------|
| GREEN | 1.0 (full) |
| BLUE | 0.75 |
| RED (but entry still fires) | 0.5 |

### Key subscores

`weekly_impulse`, `daily_impulse`, `first_green_after_pullback`, `post_pullback`, `weekly_impulse_flip_green`, `weekly_candle_green`, `weeks_in_weekly_green`, `rs_line_new_high`, `price_above_weekly_ema13`, `signal_week_partial`, `position_size_hint`

### Disqualifiers

- Weekly RED — no new longs
- GREEN but not first green — late entry warning
- First green but below weekly 13-EMA
- Sustained GREEN > 1 week — not first-green entry

---

## Stine (30-week superstock gate)

**Path:** `agents/strategies/stine/service.py`

### Rules

- **MA period:** 150 trading days (~30 weeks)
- **Above MA:** price > 150d SMA
- **Rising MA:** slope positive vs 20 bars ago
- **Near high:** within 25% of 52-week high
- **Confirmation:** Elder weekly GREEN OR Phoenix BUY/WATCH

### Entry trigger

All of above setup conditions + near-high + (Elder green OR Phoenix BUY/WATCH)

Note: Stine is permissive in backtests (many bullish FP) — may need tightening separately.

### Key subscores

`above_30w_ma`, `ma_rising`, `near_52w_high`, `dist_from_52w_high_pct`

---

## Shared: market regime

**File:** `agents/strategies/common/market_regime.py`

Used by McIntosh and others — evaluates SPY snapshot for broad tape health (`regime_ok`).

---

## Shared: recovery regime detector

**File:** `agents/strategies/common/recovery_regime.py`

See [technical-fusion-and-entry-pathways.md](./technical-fusion-and-entry-pathways.md#recovery-regime) for full criteria.

Used by `recovery_upgrade.py` to decide when Phoenix AVOID results can be upgraded to WATCH.
