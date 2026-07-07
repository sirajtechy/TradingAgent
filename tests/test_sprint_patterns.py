"""Tests for Sprint 2–4 pattern recall modules."""

from __future__ import annotations

from agents.phoenix.models import OHLCVBar
from agents.phoenix.patterns.gap_up import detect_buyable_gap_up
from agents.phoenix.patterns.pocket_pivot import detect_pocket_pivot
from agents.strategies.common.mcclellan import mcclellan_from_bars
from agents.strategies.common.models import bars_from_closes
from agents.strategies.common.td_sequential import detect_td_buy_setup
from agents.technical.backtest_signal import derive_backtest_signal
from agents.technical.entry_pathways import apply_entry_pathways
from agents.technical.fusion import build_technical_fusion
from tests.test_technical_agent import _layer, _phoenix


def _bar(close: float, *, open_: float | None = None, volume: float = 1e6, high: float | None = None, low: float | None = None):
    from datetime import date, timedelta

    d = date(2025, 1, 1)
    o = open_ if open_ is not None else close * 0.99
    h = high if high is not None else max(o, close) * 1.01
    l = low if low is not None else min(o, close) * 0.99
    return OHLCVBar(bar_date=d, open=o, high=h, low=l, close=close, volume=volume)


def test_pocket_pivot_detects_up_day_volume_surge():
    bars = []
    for i in range(12):
        c = 100.0 + i * 0.05
        if i % 2 == 0:
            bars.append(_bar(c, open_=c * 1.01, volume=900_000))
        else:
            bars.append(_bar(c, open_=c * 1.005, volume=600_000))
    bars.append(_bar(101.5, open_=100.5, volume=2_000_000))
    sig = detect_pocket_pivot(bars)
    assert sig["confirmed"] is True


def test_buyable_gap_up_requires_volume_and_upper_half():
    base = bars_from_closes([100.0] * 25)
    last = base[-1]
    gap_bar = OHLCVBar(
        bar_date=last.bar_date,
        open=105.0,
        high=108.0,
        low=104.0,
        close=107.5,
        volume=5_000_000,
    )
    bars = base[:-1] + [gap_bar]
    sig = detect_buyable_gap_up(bars, vol_avg_20=1_000_000)
    assert sig["confirmed"] is True


def test_mcclellan_proxy_on_uptrend():
    bars = bars_from_closes([100 + i * 0.5 for i in range(60)])
    mcc = mcclellan_from_bars(bars)
    assert mcc.get("oscillator") is not None


def test_entry_pathway_pocket_pivot_upgrades_avoid():
    px = _phoenix(signal="AVOID", hard_pass=False)
    px["supplemental_patterns"] = {"pocket_pivot": {"confirmed": True}}
    out = apply_entry_pathways(px, {}, snapshot=None)
    assert "pocket_pivot" in out["phoenix_entry_paths"]
    assert out["signal"] == "WATCH"
    assert out["phoenix_entry_mode"] == "pocket_pivot"


def test_technical_recall_supplemental_pocket_pivot():
    px = _phoenix(signal="AVOID", hard_pass=False)
    px["supplemental_patterns"] = {"pocket_pivot": {"confirmed": True}}
    fusion = build_technical_fusion(px, {})
    assert derive_backtest_signal(px, fusion, profile="technical_recall") == "bullish"


def test_td_buy_setup_returns_dict():
    bars = bars_from_closes([100 - i * 0.2 for i in range(20)])
    sig = detect_td_buy_setup(bars)
    assert "confirmed" in sig
