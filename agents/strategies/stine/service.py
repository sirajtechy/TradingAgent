"""Mark Stine superstock gate — price above rising 30-week (150-day) MA."""

from __future__ import annotations

from typing import List

from agents.strategies.common.features import sma_at, slope_rising, snapshot_bars
from agents.strategies.common.models import StrategyContext, StrategySignal

_MA_PERIOD = 150  # ~30 trading weeks


def analyze(ctx: StrategyContext) -> StrategySignal:
    bars = snapshot_bars(ctx.snapshot)
    phoenix = ctx.phoenix_result or {}
    ticker = ctx.ticker.upper()

    if len(bars) < 60:
        return StrategySignal(
            strategy_id="stine",
            ticker=ticker,
            as_of_date=ctx.as_of_date,
            regime_ok=False,
            setup_detected=False,
            setup_type="insufficient_data",
            entry_trigger=False,
            stop_logic={"method": "30w_ma", "level": None},
            position_tier="none",
            confidence=0.0,
            score=0.0,
            signal="neutral",
            disqualifiers=["Insufficient bars for 30-week MA gate."],
            data_quality="partial",
        )

    period = min(_MA_PERIOD, len(bars) - 1)
    ma = sma_at(bars, period)
    ma_prior = sma_at(bars, period, offset=20) if len(bars) > period + 20 else None
    price = bars[-1].close
    above = ma is not None and price > ma
    rising = slope_rising(ma, ma_prior) if ma else False

    lookback_52 = min(252, len(bars))
    high_52 = max(b.high for b in bars[-lookback_52:])
    dist_pct = ((high_52 - price) / high_52 * 100.0) if high_52 > 0 else 99.0
    near_high = dist_pct <= 25.0

    elder = (phoenix.get("elder_impulse") or {})
    weekly_green = str(elder.get("weekly_impulse") or "").upper() == "GREEN"

    setup = above and rising
    entry_trigger = setup and near_high and (weekly_green or phoenix.get("signal") in ("BUY", "WATCH"))

    score = 30.0
    if above:
        score += 25.0
    if rising:
        score += 20.0
    if near_high:
        score += 15.0
    if weekly_green:
        score += 10.0
    score = min(score, 100.0)

    disqualifiers: List[str] = []
    if not above:
        disqualifiers.append("Price below 30-week MA — Stine gate closed.")
    if not rising:
        disqualifiers.append("30-week MA not rising.")

    signal = "bullish" if entry_trigger else "neutral"

    return StrategySignal(
        strategy_id="stine",
        ticker=ticker,
        as_of_date=ctx.as_of_date,
        regime_ok=above and rising,
        setup_detected=setup,
        setup_type="30w_superstock" if setup else "below_ma",
        entry_trigger=entry_trigger,
        stop_logic={"method": "30w_ma", "level": round(ma, 2) if ma else None, "max_risk_pct": 7.0},
        position_tier="starter" if entry_trigger else "none",
        confidence=round(score, 2),
        score=round(score, 2),
        signal=signal,
        subscores={
            "above_30w_ma": 100.0 if above else 0.0,
            "ma_rising": 100.0 if rising else 0.0,
            "near_52w_high": 100.0 if near_high else 40.0,
            "dist_from_52w_high_pct": round(dist_pct, 2),
        },
        disqualifiers=disqualifiers,
        data_quality="ok",
        explanation=[
            f"30w MA ({period}d): ${ma:.2f}" if ma else "MA unavailable",
            f"Distance from 52w high: {dist_pct:.1f}%",
        ],
    )
