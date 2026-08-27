"""
config.py — PhoenixSettings: all tunable thresholds for the Phoenix Agent.

Every numeric threshold lives here so that backtests can sweep parameters
without touching business logic.  The dataclass is frozen (immutable) so
settings instances can be safely shared across LangGraph nodes.

Design notes:
  - Volume breakout multiple is 2.0× (Phoenix spec is strict — 1.5× is
    the Technical Agent; Phoenix requires the higher bar).
  - No RSI, MACD, Bollinger or Stochastics — explicitly rejected by the
    Phoenix Trader philosophy.
  - MA periods are all SMA (not EMA).
"""

from __future__ import annotations

import dataclasses


@dataclasses.dataclass(frozen=True)
class PhoenixSettings:
    """All tunable thresholds for the Phoenix trading agent."""

    # ── Volume ────────────────────────────────────────────────────────────
    volume_breakout_multiple: float = 2.0
    """Phoenix requires 2× average volume for a valid breakout (strict)."""

    volume_dryup_threshold: float = 0.75
    """Base volume < 75% of average = volume drying up (accumulation signal)."""

    volume_lookback_bars: int = 20
    """Number of bars used to compute the rolling average volume."""

    # ── MA periods (SMA only — no EMA in Phoenix) ─────────────────────────
    ma_short: int = 10
    ma_mid: int = 20
    ma_long: int = 50
    ma_trend: int = 200
    ma_40w: int = 200
    """40 weeks ≈ 200 trading days (used as macro trend context)."""

    # ── Hard pre-filters ──────────────────────────────────────────────────
    above_200dma_required: bool = True
    """Price must be above the 200-day SMA; fail-fast if not."""

    above_52w_low_pct: float = 0.30
    """
    Price must be at least 30% above the 52-week low — the standard SEPA/
    Minervini trend-template threshold. Was 0.50 until 2026-07-13; that was
    stricter than agents/strategies/minervini/trend_template.py's own
    independent check (pct_above_low >= 30.0), so the Phoenix hard filter
    could reject a stock Minervini's own logic would have accepted, before
    Minervini ever got a chance to run.
    """

    # ── Stage classification ──────────────────────────────────────────────
    stage2_only: bool = False
    """
    Deprecated as of 2026-07-13: no longer enforced by agents/phoenix/graph.py.
    Stage is now a scoring input only (see weight_stage) — every ticker that
    passes the two hard filters gets pattern/entry/risk computed and a signal
    driven by score, regardless of stage. Kept for backward compatibility with
    any external code that still reads this field; changing it has no effect
    on the graph's routing.
    """

    # ── Stage 2 slope sensitivity ─────────────────────────────────────────
    ma_slope_threshold_pct: float = 0.3
    """SMA20 must be rising by at least 0.3% vs prior bar to qualify as rising."""

    # ── Flat Base thresholds ──────────────────────────────────────────────
    flat_base_max_range_pct: float = 0.15
    """Maximum high-to-low range inside the base (<15% — tighter than Technical Agent's 25%)."""

    flat_base_min_bars: int = 20
    """Minimum bars in a flat base (~4 weeks)."""

    flat_base_max_bars: int = 120
    """Maximum bars in a flat base (~6 months)."""

    # ── VCP thresholds ────────────────────────────────────────────────────
    vcp_max_contractions: int = 3
    """Maximum number of VCP contraction cycles to look for."""

    vcp_min_depth_pct: float = 0.10
    """Each contraction must be at least 10% deep."""

    vcp_contraction_ratio: float = 0.50
    """Each successive contraction must be < 50% of the prior one (tightening)."""

    vcp_lookback_bars: int = 120
    """Bars to scan backward when searching for the VCP base peak."""

    # ── Tight Flag / Bull Flag thresholds ─────────────────────────────────
    flag_pole_min_gain_pct: float = 8.0
    """Flagpole must represent at least 8% gain from base to pole top."""

    flag_pole_max_bars: int = 15
    """Flagpole must form within 15 bars."""

    flag_max_retrace_pct: float = 0.50
    """Flag consolidation may retrace at most 50% of the flagpole."""

    flag_max_bars: int = 20
    """Maximum bars for the flag body before it's no longer a flag."""

    # ── Shakeout detection ────────────────────────────────────────────────
    shakeout_max_bars_below: int = 3
    """Dip below support must resolve within 3 bars (shakeout ≠ breakdown)."""

    shakeout_lookback_bars: int = 10
    """How many recent bars to scan for the initial dip below support."""

    # ── Pullback to MA entry ──────────────────────────────────────────────
    pullback_proximity_pct: float = 0.02
    """Price must be within 2% of MA10 or MA20 to qualify as a pullback entry."""

    pullback_prior_breakout_bars: int = 20
    """Look back this many bars for a prior breakout confirming we're in a trend."""

    # ── Scoring weights (must sum to 1.0) ─────────────────────────────────
    weight_volume: float = 0.40
    weight_structure: float = 0.30
    weight_pattern: float = 0.20
    weight_stage: float = 0.10

    # ── Signal thresholds ─────────────────────────────────────────────────
    buy_threshold: float = 65.0
    """
    Score >= 65 → BUY signal. Lowered from 70 on 2026-07-21 after the full
    48-date (2024-2025) backtest lake campaign + threshold sweep
    (pipelines/lake_sweep.py), validated with a strict 2024-calibrate /
    2025-validate split (never tuned on the year it was judged against):

        threshold  2024 precision  2025 precision  2024 TP  2025 TP
        65         55.1%           49.0%           362      167
        70 (old)   57.9%           54.9%           201      101

    Precision is nearly unchanged (within ~3-6pp, both years) but recall
    roughly doubles at 65 — meaningfully more real entries at essentially
    the same false-positive ratio. Both years' precision curves track each
    other within 1-3pp across every threshold from 40-70, which is what
    "the edge is real, not a 2024 bull-market artifact" looks like.
    """

    watch_threshold: float = 40.0
    """
    Score >= 40 → WATCH; score < 40 → AVOID. Lowered from 50 on 2026-07-14:
    both the full-universe lake data and an independent IT-sector audit found
    a cluster of real movers with detected patterns scoring 40-48. WATCH is
    advisory (feeds the watchlist and strategy agents, not buy orders), so
    widening this funnel adds recall without touching BUY precision.
    """

    # ── Risk management ───────────────────────────────────────────────────
    stop_buffer_pct: float = 0.001
    """0.1% below the Low Of breakout Candle (LOC) for the hard stop."""

    target_multiplier_1: float = 1.0
    """First price target = entry + 1× measured base height."""

    target_multiplier_2: float = 1.5
    """Second price target = entry + 1.5× measured base height."""

    capital_risk_pct: float = 0.01
    """1% of account size at risk per trade for position sizing."""

    # ── Extension / chase guardrails (informational; signal unchanged) ───
    extension_daily_warn_pct: float = 5.0
    """Flag when 5-bar daily return >= this percent."""

    extension_daily_severe_pct: float = 10.0
    """Flag when 10-bar daily return >= this percent."""

    extension_weekly_warn_pct: float = 5.0
    """Flag when 1-week return >= this percent."""

    extension_weekly_severe_pct: float = 10.0
    """Flag when 4-week return >= this percent."""

    def __post_init__(self) -> None:
        total = self.weight_volume + self.weight_structure + self.weight_pattern + self.weight_stage
        if abs(total - 1.0) > 1e-6:
            raise ValueError(
                f"PhoenixSettings: scoring weights must sum to 1.0, got {total:.4f}"
            )
