"""
Elder Impulse System — weekly and daily GREEN / BLUE / RED states.

Uses only bars on or before the snapshot as-of date (no lookahead).

Entry streamlining (first green after pullback):
  - Pullback: >= 2 consecutive down weeks (close < prior close) in the 8 weeks
    before the signal week.
  - First green: first weekly bar with close > open after that pullback segment.
  - Flip: weekly impulse transitions into GREEN on the signal (completed) week.
  - Partial ISO weeks (Mon–Thu signal) evaluate the last *completed* week.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Any, Dict, List, Optional, Tuple

from agents.phoenix.models import OHLCVBar, PhoenixSnapshot

from agents.strategies.common.features import (
    compute_rs_line_new_high,
    ema_series,
    resample_to_weekly,
)


ImpulseColor = str  # GREEN | BLUE | RED


@dataclass
class ElderImpulseState:
    weekly_impulse: ImpulseColor
    daily_impulse: ImpulseColor
    ema13_rising: bool
    macd_hist_rising: bool
    price_above_ema13: bool
    weekly_ema13: Optional[float]
    weekly_macd_hist: Optional[float]
    rs_line_new_high: bool
    rs_line_value: Optional[float]
    prior_weekly_impulse: ImpulseColor = "BLUE"
    weekly_impulse_flip_green: bool = False
    weekly_candle_green: bool = False
    weeks_in_weekly_green: int = 0
    post_pullback: bool = False
    first_green_after_pullback: bool = False
    signal_week_partial: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "weekly_impulse": self.weekly_impulse,
            "daily_impulse": self.daily_impulse,
            "ema13_rising": self.ema13_rising,
            "macd_hist_rising": self.macd_hist_rising,
            "price_above_weekly_ema13": self.price_above_ema13,
            "weekly_ema13": self.weekly_ema13,
            "weekly_macd_hist": self.weekly_macd_hist,
            "rs_line_new_high": self.rs_line_new_high,
            "rs_line_value": self.rs_line_value,
            "prior_weekly_impulse": self.prior_weekly_impulse,
            "weekly_impulse_flip_green": self.weekly_impulse_flip_green,
            "weekly_candle_green": self.weekly_candle_green,
            "weeks_in_weekly_green": self.weeks_in_weekly_green,
            "post_pullback": self.post_pullback,
            "first_green_after_pullback": self.first_green_after_pullback,
            "signal_week_partial": self.signal_week_partial,
        }


def _macd_histogram(closes: List[float]) -> tuple[List[Optional[float]], List[Optional[float]], List[Optional[float]]]:
    ema12 = ema_series(closes, 12)
    ema26 = ema_series(closes, 26)
    macd: List[Optional[float]] = []
    for a, b in zip(ema12, ema26):
        if a is None or b is None:
            macd.append(None)
        else:
            macd.append(a - b)
    macd_vals = [m if m is not None else 0.0 for m in macd]
    signal = ema_series(macd_vals, 9)
    hist: List[Optional[float]] = []
    for m, s in zip(macd, signal):
        if m is None or s is None:
            hist.append(None)
        else:
            hist.append(m - s)
    return macd, signal, hist


def _impulse_from_closes(closes: List[float], *, ema_period: int = 13) -> tuple[ImpulseColor, bool, bool, Optional[float], Optional[float]]:
    if len(closes) < ema_period + 2:
        return "BLUE", False, False, None, None

    ema13 = ema_series(closes, ema_period)
    _, _, hist = _macd_histogram(closes)

    ema_now = ema13[-1]
    ema_prior = ema13[-2]
    hist_now = hist[-1]
    hist_prior = hist[-2]

    ema13_rising = (
        ema_now is not None
        and ema_prior is not None
        and ema_now > ema_prior
    )
    hist_rising = (
        hist_now is not None
        and hist_prior is not None
        and hist_now > hist_prior
    )

    if ema13_rising and hist_rising:
        color: ImpulseColor = "GREEN"
    elif not ema13_rising and not hist_rising:
        color = "RED"
    else:
        color = "BLUE"

    return color, ema13_rising, hist_rising, ema_now, hist_now if hist_now is not None else None


def _impulse_color(closes: List[float]) -> ImpulseColor:
    return _impulse_from_closes(closes)[0]


def _weekly_candle_green(bar: OHLCVBar) -> bool:
    return bar.close > bar.open


def _down_week(weekly_bars: List[OHLCVBar], idx: int) -> bool:
    if idx <= 0 or idx >= len(weekly_bars):
        return False
    return weekly_bars[idx].close < weekly_bars[idx - 1].close


def _detect_pullback(weekly_bars: List[OHLCVBar], end_idx: int, *, lookback: int = 8) -> bool:
    """>= 2 consecutive down weeks in the window before ``end_idx``."""
    if end_idx < 2:
        return False
    start = max(1, end_idx - lookback)
    down_streak = 0
    max_streak = 0
    for i in range(start, end_idx):
        if _down_week(weekly_bars, i):
            down_streak += 1
            max_streak = max(max_streak, down_streak)
        else:
            down_streak = 0
    return max_streak >= 2


def _recovery_start_idx(weekly_bars: List[OHLCVBar], end_idx: int) -> int:
    """
    First week of the recovery leg ending at ``end_idx``.

    Finds the most recent down-streak before ``end_idx`` and returns the week after it.
    """
    if end_idx < 1:
        return end_idx
    for k in range(end_idx - 1, 0, -1):
        if not _down_week(weekly_bars, k):
            continue
        s = k
        while s >= 1 and _down_week(weekly_bars, s):
            s -= 1
        return s + 1
    return end_idx


def _first_green_candle_after_pullback(weekly_bars: List[OHLCVBar], end_idx: int) -> bool:
    """
    ``end_idx`` week is close > open and is the first such week after the pullback.
    """
    if end_idx < 1 or end_idx >= len(weekly_bars):
        return False
    if not _weekly_candle_green(weekly_bars[end_idx]):
        return False
    if not _detect_pullback(weekly_bars, end_idx):
        return False

    recovery_start = _recovery_start_idx(weekly_bars, end_idx)
    green_weeks = [
        j
        for j in range(recovery_start, end_idx + 1)
        if _weekly_candle_green(weekly_bars[j])
    ]
    return green_weeks == [end_idx]


def _weeks_in_weekly_green(weekly_closes: List[float], *, min_bars: int = 15) -> int:
    count = 0
    for n in range(len(weekly_closes), min_bars - 1, -1):
        color = _impulse_color(weekly_closes[:n])
        if color == "GREEN":
            count += 1
        else:
            break
    return count


def _weekly_impulse_flip(weekly_closes: List[float]) -> Tuple[ImpulseColor, ImpulseColor, bool]:
    if len(weekly_closes) < 15:
        return "BLUE", "BLUE", False
    prior = _impulse_color(weekly_closes[:-1])
    current = _impulse_color(weekly_closes)
    return prior, current, prior != "GREEN" and current == "GREEN"


def _signal_week_partial(weekly_bars: List[OHLCVBar], as_of: date) -> bool:
    if not weekly_bars:
        return False
    last = weekly_bars[-1]
    same_week = last.bar_date.isocalendar()[:2] == as_of.isocalendar()[:2]
    return same_week and as_of.weekday() < 4  # Mon–Thu: current week still open


def _eval_week_index(weekly_bars: List[OHLCVBar], as_of: date) -> int:
    """Index of the completed (or current) week used for first-green detection."""
    if not weekly_bars:
        return -1
    if _signal_week_partial(weekly_bars, as_of) and len(weekly_bars) >= 2:
        return len(weekly_bars) - 2
    return len(weekly_bars) - 1


def _empty_state() -> ElderImpulseState:
    return ElderImpulseState(
        weekly_impulse="BLUE",
        daily_impulse="BLUE",
        ema13_rising=False,
        macd_hist_rising=False,
        price_above_ema13=False,
        weekly_ema13=None,
        weekly_macd_hist=None,
        rs_line_new_high=False,
        rs_line_value=None,
    )


def compute_elder_impulse(
    ticker_bars: List[OHLCVBar],
    spy_bars: Optional[List[OHLCVBar]] = None,
) -> ElderImpulseState:
    """Compute weekly + daily Elder impulse, RS leadership, and first-green-after-pullback."""
    if len(ticker_bars) < 30:
        return _empty_state()

    as_of = ticker_bars[-1].bar_date
    daily_closes = [b.close for b in ticker_bars]
    daily_color, _, _, _, _ = _impulse_from_closes(daily_closes)

    weekly_bars = resample_to_weekly(ticker_bars)
    weekly_closes = [b.close for b in weekly_bars]
    weekly_color, ema_rising, hist_rising, weekly_ema13, weekly_hist = _impulse_from_closes(
        weekly_closes,
    )

    price_above = weekly_ema13 is not None and daily_closes[-1] > weekly_ema13

    rs_new_high = False
    rs_val: Optional[float] = None
    if spy_bars:
        rs_new_high, rs_val = compute_rs_line_new_high(ticker_bars, spy_bars)

    partial = _signal_week_partial(weekly_bars, as_of)
    eval_idx = _eval_week_index(weekly_bars, as_of)
    post_pullback = _detect_pullback(weekly_bars, eval_idx) if eval_idx >= 0 else False
    first_green_candle = (
        _first_green_candle_after_pullback(weekly_bars, eval_idx) if eval_idx >= 0 else False
    )

    eval_closes = weekly_closes[: eval_idx + 1] if eval_idx >= 0 else weekly_closes
    prior_color, eval_color, flip_green = _weekly_impulse_flip(eval_closes)
    weeks_green = _weeks_in_weekly_green(eval_closes)
    candle_green = (
        _weekly_candle_green(weekly_bars[eval_idx]) if 0 <= eval_idx < len(weekly_bars) else False
    )

    first_green = bool(
        first_green_candle
        and flip_green
        and weeks_green <= 1
        and eval_color == "GREEN"
    )

    return ElderImpulseState(
        weekly_impulse=weekly_color,
        daily_impulse=daily_color,
        ema13_rising=ema_rising,
        macd_hist_rising=hist_rising,
        price_above_ema13=price_above,
        weekly_ema13=round(weekly_ema13, 4) if weekly_ema13 is not None else None,
        weekly_macd_hist=round(weekly_hist, 4) if weekly_hist is not None else None,
        rs_line_new_high=rs_new_high,
        rs_line_value=rs_val,
        prior_weekly_impulse=prior_color,
        weekly_impulse_flip_green=flip_green,
        weekly_candle_green=candle_green,
        weeks_in_weekly_green=weeks_green,
        post_pullback=post_pullback,
        first_green_after_pullback=first_green,
        signal_week_partial=partial,
    )


def compute_elder_impulse_from_snapshot(
    snapshot: Optional[PhoenixSnapshot],
    spy_snapshot: Optional[PhoenixSnapshot] = None,
) -> Optional[Dict[str, Any]]:
    if snapshot is None:
        return None
    bars = getattr(snapshot, "bars", None)
    if not bars:
        return None
    spy_bars = list(spy_snapshot.bars) if spy_snapshot and getattr(spy_snapshot, "bars", None) else None
    return compute_elder_impulse(list(bars), spy_bars).to_dict()
