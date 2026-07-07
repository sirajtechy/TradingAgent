# Planned: ATR/SMA50 Exit Ladder (Scale-Out Rules)

**Status:** DEFERRED — documentation only; **do not implement strategy code in this phase**  
**Last updated:** 2026-06-19  
**Source artifacts:**
- Infographic set (10-year US study, 2016–2026):  
  - `assets/image-b1511810-2540-4ef0-95de-b33fe1fa8f6c.png` (scope, clean filters, liquidity tiers, scale-out ladder)  
  - `assets/image-9be64f16-4fd2-4dd7-b1db-db9448188312.png` (heavy-leg tail, famous-name peaks, filter rationale, tier stability)

---

## Summary

Production-ready **exit / trim rules** for extended Stage-2 legs, derived from a per-leg histogram of peak extension above SMA50 measured in ATR units.

**Core rule:** *Trim hard at 7 ATR; hold a small runner only above 11 ATR (Light liquidity only).*

**Standard formula (corrected):**

```
extension_atr = (Close - SMA50) / ATR(14)
```

Do **not** use the inflated variant `((Close/SMA50)-1)/(ATR/Close)` — it overstates extension (~8 ATR reads as ~11.2).

---

## Study scope (from infographics)

| Item | Value |
|------|-------|
| Universe | 5,998 US common stocks, price > $3, pre-IPO excluded |
| Window | ~10 years (2016–2026) |
| Stock-days | 10.14M |
| Legs above SMA50 | 403,307 total → **382,252 clean legs** after filters |
| Legs reaching ≥ 7 ATR | 3,806 (clean) |

**Leg definition:** Continuous span where `Close > SMA50`. One observation per leg = **peak** `(Close - SMA50) / ATR(14)` during that leg (per-leg, not per-day — avoids double-counting days at the same extension).

---

## Clean filters (artifact removal)

Applied before probability / ladder stats:

1. **Gap filter** — Drop any leg with a single day where `|Close/PrevClose - 1| > 25%`. Removes FDA pops, reverse-merger spikes, penny pumps.
2. **Pin filter** — Drop legs where the smallest 20-bar in-leg ATR% falls below 40% of the 30-bar pre-leg ATR%. Catches acquisition pins (price flat while SMA50 catches up).

**Impact:** ~17% of “ever reached” counts removed. Example filtered symbols: SLNO (FDA gap+pin), HTZ (post-bankruptcy pin), CPRI (tender pin).

---

## Reach probabilities (clean legs, of 5,998 stocks)

| Level | Clean % | Notes |
|-------|---------|-------|
| ≥ 7 ATR | 61.9% | “Three of five tradable names” ever touch 7 in a leg |
| ≥ 8 ATR | ~40% | |
| ≥ 9 ATR | ~25% | |
| ≥ 10 ATR | 16.6% | Even TSLA/AAPL/NFLX clean peaks ≈ 10.0–10.2 in 10y |
| ≥ 11 ATR | rare | Heavy/Medium: **zero** clean legs past 11 in 10y |
| ≥ 15 ATR | 1.2% | Deep tail |
| ≥ 20 ATR | 0.1% | ~4 names in 10y |

---

## Liquidity tiers (measured at leg start, point-in-time dollar volume)

| Tier | Daily $ volume | Ladder behavior |
|------|----------------|-----------------|
| **Heavy** | ≥ $50M | Tightest tail; only 4 clean legs > 11 ATR in 10y (STLA, EME, CM, PVH) |
| **Medium** | $10M–$50M | Same shape as Heavy |
| **Light** | $1M–$10M | Fattest tail; 14 legs > 11 ATR; **only tier** with meaningful 11→12 continuation (~42.9%) |
| Excluded | < $1M/day | Out of study |

**Tier stability:** Peak distribution shape (cliff at 7, thin tail past 11) is stable across tiers; only **runner sizing** differs for Light names.

---

## Scale-out ladder (production exit logic)

| Extension touch | Action | Rationale |
|-----------------|--------|-----------|
| **7 ATR** (first touch) | Trim **~65%** of position | ~65% of legs that touch 7 peak there (“the cliff”) |
| **8, 9, 10, 11 ATR** | Scale out remaining at each whole level | Harvest declining continuation probability between levels |
| **11 ATR** | Final exit for **Heavy + Medium** | Zero clean Heavy/Medium legs continued past 11 |
| **> 11 ATR** | Hold **small runner** only for **Light** liquidity | Only tier with statistically meaningful tail |

**Spirit:** Trim hard at 7; runner above 11 only when liquidity tier justifies it.

---

## Fit to MyTradingSpace (future integration — not built)

| System area | Fit |
|-------------|-----|
| **Phoenix** | Complements existing `trade_levels` (`target_1`, `target_2`, `stop_price`) and `agents/phoenix/extension.py` chase guard. Exit ladder is a **post-entry scale-out overlay**, not a replacement for Phoenix BUY/WATCH/AVOID. |
| **4 strategy modules** (Minervini, Moglen, Breitstein, McIntosh) | Minervini `chase_guard` already penalizes extended entries; this ladder governs **exits** once in a winning leg. Moglen gap/super-gap setups may reach 7 ATR faster — ladder provides deterministic trim discipline. |
| **Portfolio engine** | Could feed `agents/portfolio/rebalancer.py` trim hints (partial de-risk before FRR exit rank). Not wired today. |
| **Research Lab** | Natural dashboard panel on `/research/analyze`: live `(Close-SMA50)/ATR`, tier badge, suggested trim %. Requires Polygon PIT bars (already used by Phoenix). |
| **Backtest / confusion matrix** | Separate ground-truth label from “BUY precision” — measures **exit timing quality** (did price peak within N ATR of trim level?). See `docs/confusion-matrix-backtest-plan.md` Phase 4. |

---

## Implementation backlog (when promoted from DEFERRED)

1. **`agents/phoenix/extension.py` or new `agents/exit/atr_ladder.py`** — Pure function: inputs `(close, sma50, atr14, avg_dollar_volume)` → `{extension_atr, tier, trim_pct, runner_allowed}`.
2. **Wire into `trade_levels`** — Optional `scale_out_ladder[]` on Phoenix analyze output.
3. **Backtest harness** — Per-leg simulation on historical Polygon bars with gap/pin filters.
4. **Research Lab UI** — Extension gauge + tier on analyze hero card.
5. **Portfolio hook** — Optional `--exit-ladder` flag on allocate/backtest (Phase 2).

---

## References

- Phoenix extension (no lookahead): `agents/phoenix/extension.py`
- Phoenix trade levels contract: `docs/CHANGELOG.md` (2026 entries), `scripts/lib/run_bundle.py`
- Backtest no-lookahead rules: `docs/BACKTEST_PLAYBOOK.md`
- Prior system map: `docs/MYTRADINGSPACE_ONE_PAGER.md`
