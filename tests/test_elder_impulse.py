"""Tests for Elder impulse and RS line features."""

from __future__ import annotations

from datetime import date, timedelta

from agents.phoenix.models import OHLCVBar
from agents.strategies.common.features import compute_rs_line_new_high, resample_to_weekly
from agents.strategies.common.models import bars_from_closes
from agents.strategies.elder import impulse as elder_impulse_mod
from agents.strategies.elder.impulse import compute_elder_impulse
from agents.technical.entry_pathways import apply_entry_pathways


def _rising_closes(n: int = 280, start: float = 50.0) -> list[float]:
    out = []
    p = start
    for _ in range(n):
        p *= 1.003
        out.append(round(p, 2))
    return out


def test_resample_to_weekly_produces_bars():
    bars = bars_from_closes(_rising_closes(30))
    weekly = resample_to_weekly(bars)
    assert len(weekly) >= 4
    assert weekly[-1].close >= weekly[0].close


def test_rs_line_new_high_on_outperformance():
    ticker = bars_from_closes(_rising_closes(280, start=100.0))
    spy = bars_from_closes([100.0] * 280)
    is_new, val = compute_rs_line_new_high(ticker, spy, lookback=60)
    assert val is not None
    assert is_new is True


def test_elder_impulse_green_on_uptrend():
    bars = bars_from_closes(_rising_closes(300))
    state = compute_elder_impulse(bars, bars)
    assert state.weekly_impulse in ("GREEN", "BLUE")
    assert state.daily_impulse in ("GREEN", "BLUE", "RED")


def test_entry_pathway_weekly_impulse_upgrades_avoid():
    bars = bars_from_closes(_rising_closes(300))
    from agents.phoenix.models import PhoenixRequest, PhoenixSnapshot, SMABundle

    snap = PhoenixSnapshot(
        request=PhoenixRequest(ticker="TEST", as_of_date=bars[-1].bar_date),
        bars=bars,
        smas=SMABundle(
            sma10=bars[-1].close * 0.99,
            sma20=bars[-1].close * 0.97,
            sma50=bars[-1].close * 0.92,
            sma200=bars[-1].close * 0.80,
            sma40w=bars[-1].close * 0.82,
            sma10_prior=bars[-1].close * 0.985,
            sma20_prior=bars[-1].close * 0.965,
            sma50_prior=bars[-1].close * 0.915,
            sma200_prior=bars[-1].close * 0.795,
        ),
        vol_avg_20=1_000_000,
        high_52w=bars[-1].close * 1.05,
        low_52w=bars[-1].close * 0.55,
        as_of_price=bars[-1].close,
        as_of_price_date=bars[-1].bar_date,
    )
    phoenix = {
        "signal": "AVOID",
        "hard_filter_passed": False,
        "phoenix_entry_mode": "standard",
    }
    layers = {
        "elder": {
            "subscores": {
                "weekly_impulse": "GREEN",
                "daily_impulse": "BLUE",
                "price_above_weekly_ema13": True,
                "rs_line_new_high": True,
                "first_green_after_pullback": True,
                "weekly_impulse_flip_green": True,
            }
        }
    }
    out = apply_entry_pathways(phoenix, layers, snapshot=snap)
    assert out["signal"] == "WATCH"
    assert out["phoenix_entry_mode"] == "weekly_impulse"
    assert "weekly_impulse" in out["phoenix_entry_paths"]


def _weekly_bar(week_idx: int, open_: float, close: float) -> OHLCVBar:
    d = date(2025, 1, 6) + timedelta(weeks=week_idx)
    hi = max(open_, close) * 1.01
    lo = min(open_, close) * 0.99
    return OHLCVBar(bar_date=d, open=open_, high=hi, low=lo, close=close, volume=1_000_000)


def test_pullback_and_first_green_candle_helpers():
    weeks = [
        _weekly_bar(0, 100, 98),
        _weekly_bar(1, 98, 96),
        _weekly_bar(2, 96, 94),
        _weekly_bar(3, 94, 97),
    ]
    assert elder_impulse_mod._detect_pullback(weeks, 3) is True
    assert elder_impulse_mod._first_green_candle_after_pullback(weeks, 3) is True
    weeks.append(_weekly_bar(4, 97, 101))
    assert elder_impulse_mod._first_green_candle_after_pullback(weeks, 4) is False


def test_sustained_green_not_first_green_after_pullback():
    """Long uptrend should not qualify as first-green-after-pullback."""
    bars = bars_from_closes(_rising_closes(300))
    state = compute_elder_impulse(bars, bars)
    assert state.weekly_impulse in ("GREEN", "BLUE")
    assert state.first_green_after_pullback is False
    assert state.weeks_in_weekly_green >= 0
