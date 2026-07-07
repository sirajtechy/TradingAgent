from __future__ import annotations

from datetime import date

import pandas as pd

from agents.technical.pullback_reversal import detect_pullback_reversal


def _df(closes, volumes=None, opens=None, highs=None, lows=None):
    n = len(closes)
    volumes = volumes or [1_000_000] * n
    opens = opens or [c * 0.999 for c in closes]
    highs = highs or [max(o, c) * 1.005 for o, c in zip(opens, closes)]
    lows = lows or [min(o, c) * 0.995 for o, c in zip(opens, closes)]
    idx = pd.date_range(end=date(2025, 1, 15), periods=n, freq="B")
    return pd.DataFrame(
        {"Open": opens, "High": highs, "Low": lows, "Close": closes, "Volume": volumes},
        index=idx,
    )


def _uptrend_pullback_reversal(n_base=80):
    # Steady uptrend, then 4-day pullback to the 20d average, then a strong
    # green reversal bar.
    closes = [100 * (1.004**i) for i in range(n_base)]
    peak = closes[-1]
    pullback = [peak * f for f in (0.99, 0.975, 0.965, 0.955)]
    closes.extend(pullback)
    reversal_close = pullback[-1] * 1.02
    closes.append(reversal_close)
    df = _df(closes)
    # Make the last bar an unambiguous reversal: open low, close near high.
    df.iloc[-1, df.columns.get_loc("Open")] = pullback[-1] * 0.995
    df.iloc[-1, df.columns.get_loc("High")] = reversal_close * 1.002
    df.iloc[-1, df.columns.get_loc("Low")] = pullback[-1] * 0.99
    return df


def test_detects_standard_pullback_reversal():
    res = detect_pullback_reversal(_uptrend_pullback_reversal())
    assert res["detected"] is True
    assert res["tier"] in ("standard", "strict")


def test_rejects_plain_uptrend_without_pullback():
    closes = [100 * (1.004**i) for i in range(90)]
    res = detect_pullback_reversal(_df(closes))
    assert res["detected"] is False
    assert res["checks"]["pulled_back"] is False


def test_rejects_downtrend():
    closes = [100 * (0.995**i) for i in range(90)]
    res = detect_pullback_reversal(_df(closes))
    assert res["detected"] is False
    assert res["checks"]["trend_ok"] is False


def test_rejects_pullback_without_reversal_bar():
    df = _uptrend_pullback_reversal()
    # Last bar red instead of green.
    last_close = float(df["Close"].iloc[-2]) * 0.99
    df.iloc[-1, df.columns.get_loc("Close")] = last_close
    df.iloc[-1, df.columns.get_loc("Open")] = last_close * 1.01
    res = detect_pullback_reversal(df)
    assert res["detected"] is False
    assert res["checks"]["reversal_bar"] is False


def test_rejects_illiquid_name():
    df = _uptrend_pullback_reversal()
    df["Volume"] = 100  # ~$10k/day traded
    res = detect_pullback_reversal(df)
    assert res["detected"] is False
    assert res["checks"]["liquid"] is False


def test_too_few_bars():
    closes = [100.0] * 30
    res = detect_pullback_reversal(_df(closes))
    assert res["detected"] is False
    assert res["checks"]["enough_bars"] is False
