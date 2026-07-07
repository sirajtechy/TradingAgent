"""Alexander Elder — first weekly green after pullback + RS line leadership."""

from __future__ import annotations

from typing import List

from agents.strategies.common.features import snapshot_bars
from agents.strategies.common.models import StrategyContext, StrategySignal

from .impulse import compute_elder_impulse


def analyze(ctx: StrategyContext) -> StrategySignal:
    bars = snapshot_bars(ctx.snapshot)
    spy_bars = snapshot_bars(ctx.spy_snapshot)
    phoenix = ctx.phoenix_result or {}

    if len(bars) < 30:
        return StrategySignal(
            strategy_id="elder",
            ticker=ctx.ticker.upper(),
            as_of_date=ctx.as_of_date,
            regime_ok=False,
            setup_detected=False,
            setup_type="insufficient_data",
            entry_trigger=False,
            stop_logic={"method": "weekly_swing_low"},
            position_tier="none",
            confidence=0.0,
            score=0.0,
            signal="neutral",
            disqualifiers=["Insufficient bars for weekly impulse."],
            data_quality="partial",
        )

    state = compute_elder_impulse(bars, spy_bars if spy_bars else None)
    sub = state.to_dict()

    weekly = state.weekly_impulse
    daily = state.daily_impulse
    green_weekly = weekly == "GREEN"
    red_weekly = weekly == "RED"
    red_daily = daily == "RED"
    first_green = state.first_green_after_pullback

    # First completed weekly green after pullback + reclaim of weekly 13-EMA + daily not RED.
    entry_trigger = (
        first_green
        and state.price_above_ema13
        and not red_daily
    )

    score = 20.0
    if first_green:
        score += 45.0
    elif green_weekly:
        score += 15.0
    elif weekly == "BLUE":
        score += 5.0
    if state.price_above_ema13:
        score += 10.0
    if state.rs_line_new_high and first_green:
        score += 15.0
    if not red_daily:
        score += 5.0
    score = min(score, 100.0)

    disqualifiers: List[str] = []
    if red_weekly:
        disqualifiers.append("Weekly Elder impulse RED — no new longs.")
    if green_weekly and not first_green:
        disqualifiers.append(
            "Weekly GREEN but not first green after pullback — wait for flip week or avoid late entry."
        )
    if first_green and not state.price_above_ema13:
        disqualifiers.append("First green week but price below weekly 13-EMA — wait for reclaim.")
    if state.weeks_in_weekly_green > 1:
        disqualifiers.append(
            f"Sustained weekly GREEN ({state.weeks_in_weekly_green} weeks) — not first-green entry."
        )

    if entry_trigger:
        signal = "bullish"
    elif red_weekly:
        signal = "neutral"
    else:
        signal = "neutral"

    size_hint = 0.0
    if entry_trigger and daily == "GREEN":
        size_hint = 1.0
    elif entry_trigger and daily == "BLUE":
        size_hint = 0.75
    elif entry_trigger and red_daily:
        size_hint = 0.5

    sub["position_size_hint"] = size_hint

    risk = phoenix.get("risk") or {}
    explanation = [
        f"Weekly impulse {weekly} (prior {state.prior_weekly_impulse}), daily {daily}.",
        f"First green after pullback={first_green}, flip={state.weekly_impulse_flip_green}.",
        f"Weeks in GREEN={state.weeks_in_weekly_green}, candle green={state.weekly_candle_green}.",
    ]
    if state.rs_line_new_high and first_green:
        explanation.append("RS line at new high vs SPY — leadership on flip week.")
    if state.signal_week_partial:
        explanation.append("Signal uses last completed week (current ISO week still open).")

    return StrategySignal(
        strategy_id="elder",
        ticker=ctx.ticker.upper(),
        as_of_date=ctx.as_of_date,
        regime_ok=first_green,
        setup_detected=first_green and state.price_above_ema13,
        setup_type="first_green_after_pullback" if first_green else "none",
        entry_trigger=entry_trigger,
        stop_logic={
            "method": "prior_weekly_swing_low",
            "level": risk.get("stop_price"),
            "max_risk_pct": risk.get("stop_pct") or 7.5,
        },
        position_tier="full" if size_hint >= 1.0 else ("starter" if size_hint > 0 else "none"),
        confidence=min(score / 100.0, 1.0),
        score=score,
        signal=signal,
        disqualifiers=disqualifiers,
        subscores=sub,
        explanation=explanation,
        data_quality="good",
    )
