"""Pullback-reversal setup detector (audition module — not wired into fusion).

Targets the setup class Phoenix's breakout-oriented pattern library cannot
see: an intact uptrend that pulls back for several days, dips to/near a
rising moving average, then prints a reversal bar. In the 2022-09/2023-03/
2025-01 technical audits, 82 of 122 target-hitting names Phoenix scored
AVOID/no-pattern were in exactly this posture at signal date.

Deterministic, price/volume only, point-in-time safe: callers must pass
daily bars ending at the signal date (no forward data).

Tiers:
  standard — trend + pullback + reversal bar + liquidity
  strict   — standard + long-term trend (SMA200) + RSI(3) oversold in the
             pullback + volume expansion on the reversal bar
"""

from __future__ import annotations

from typing import Any, Dict, Optional

import pandas as pd

MIN_BARS = 60
MIN_BARS_STRICT = 210
MIN_AVG_DOLLAR_VOLUME = 500_000.0


def _rsi(close: pd.Series, period: int = 3) -> pd.Series:
    delta = close.diff()
    gain = delta.clip(lower=0.0).rolling(period, min_periods=period).mean()
    loss = (-delta.clip(upper=0.0)).rolling(period, min_periods=period).mean()
    rs = gain / loss.replace(0.0, float("nan"))
    rsi = 100.0 - 100.0 / (1.0 + rs)
    return rsi.fillna(100.0)


def detect_pullback_reversal(df: Optional[pd.DataFrame]) -> Dict[str, Any]:
    """
    Evaluate the last bar of ``df`` as a potential pullback-reversal entry.

    Returns {"detected": bool, "tier": "strict"|"standard"|None,
             "checks": {...}, "metrics": {...}}.
    """
    out: Dict[str, Any] = {"detected": False, "tier": None, "checks": {}, "metrics": {}}
    if df is None or len(df) < MIN_BARS:
        out["checks"]["enough_bars"] = False
        return out

    close = df["Close"].astype(float)
    high = df["High"].astype(float)
    low = df["Low"].astype(float)
    open_ = df["Open"].astype(float)
    volume = df["Volume"].astype(float)

    c = float(close.iloc[-1])
    sma20 = close.rolling(20).mean()
    sma50 = close.rolling(50).mean()
    s20, s50 = float(sma20.iloc[-1]), float(sma50.iloc[-1])

    # 1. Trend intact: above a rising 50-day average.
    sma50_rising = float(sma50.iloc[-1]) > float(sma50.iloc[-11])
    trend_ok = c > s50 and sma50_rising

    # 2. Pullback: off the 10-day high going into today, but not broken.
    high10_prior = float(close.iloc[-11:-1].max())
    prev_c = float(close.iloc[-2])
    off_high_pct = (prev_c / high10_prior - 1.0) * 100.0 if high10_prior > 0 else 0.0
    ret5_prior = (prev_c / float(close.iloc[-7]) - 1.0) * 100.0 if len(close) >= 7 else 0.0
    pulled_back = off_high_pct <= -3.0 or ret5_prior <= -2.0
    not_broken = (c / high10_prior - 1.0) * 100.0 >= -15.0 if high10_prior > 0 else False

    # 3. Dip reached the 20-day average zone.
    dip_low = float(low.iloc[-3:].min())
    near_support = dip_low <= s20 * 1.01

    # 4. Reversal bar today: green, above prior close, strong close in range.
    bar_h, bar_l = float(high.iloc[-1]), float(low.iloc[-1])
    bar_range = bar_h - bar_l
    close_position = (c - bar_l) / bar_range if bar_range > 0 else 1.0
    reversal_bar = c > float(open_.iloc[-1]) and c > prev_c and close_position >= 0.6

    # 5. Tradability.
    adv20 = float((close * volume).rolling(20).mean().iloc[-1])
    liquid = adv20 >= MIN_AVG_DOLLAR_VOLUME

    checks = {
        "enough_bars": True,
        "trend_ok": bool(trend_ok),
        "pulled_back": bool(pulled_back),
        "not_broken": bool(not_broken),
        "near_support": bool(near_support),
        "reversal_bar": bool(reversal_bar),
        "liquid": bool(liquid),
    }
    standard = all(checks.values())

    # Strict tier: secular trend, real oversold, conviction volume.
    rsi3 = _rsi(close, 3)
    rsi_oversold = bool((rsi3.iloc[-4:-1] < 30.0).any())
    vol_avg20 = float(volume.rolling(20).mean().iloc[-2]) if len(volume) >= 21 else 0.0
    vol_expansion = float(volume.iloc[-1]) >= 1.2 * vol_avg20 if vol_avg20 > 0 else False
    above_sma200 = False
    if len(close) >= MIN_BARS_STRICT:
        above_sma200 = c > float(close.rolling(200).mean().iloc[-1])
    strict = standard and above_sma200 and rsi_oversold and vol_expansion

    checks["rsi3_oversold"] = rsi_oversold
    checks["volume_expansion"] = bool(vol_expansion)
    checks["above_sma200"] = bool(above_sma200)

    out["checks"] = checks
    out["metrics"] = {
        "close": round(c, 4),
        "pct_vs_sma20": round((c / s20 - 1.0) * 100.0, 2) if s20 else None,
        "pct_vs_sma50": round((c / s50 - 1.0) * 100.0, 2) if s50 else None,
        "off_10d_high_pct": round(off_high_pct, 2),
        "ret5_prior_pct": round(ret5_prior, 2),
        "rsi3": round(float(rsi3.iloc[-1]), 1),
        "close_position_in_bar": round(close_position, 2),
        "avg_dollar_volume_20d": round(adv20, 0),
    }
    if strict:
        out["detected"] = True
        out["tier"] = "strict"
    elif standard:
        out["detected"] = True
        out["tier"] = "standard"
    return out
