"""Darvas Box — stair-step consolidation breakout (Nicolas Darvas)."""

from __future__ import annotations

from typing import List, Optional

from ..config import PhoenixSettings
from ..models import OHLCVBar, PatternMatch


def _detect_darvas_box(
    bars: List[OHLCVBar],
    vol_avg_20: float,
    settings: PhoenixSettings,
) -> Optional[PatternMatch]:
    """
    Box forms after a significant high: >= 3 bars without a new high, then
    breakout above box top on volume >= 1.5× box average volume.
    """
    min_box_bars = 3
    max_box_bars = 40
    lookback = min(120, len(bars) - 1)
    if lookback < min_box_bars + 10 or vol_avg_20 <= 0:
        return None

    window = bars[-(lookback + 1) : -1]
    if len(window) < min_box_bars + 5:
        return None

    # Prior advance: high in first third of window should exceed lows by >= 8%
    third = max(5, len(window) // 3)
    prior_high = max(b.high for b in window[:third])
    prior_low = min(b.low for b in window[:third])
    if prior_low <= 0 or (prior_high - prior_low) / prior_low < 0.08:
        return None

    best: Optional[PatternMatch] = None
    best_conf = -1.0

    for box_len in range(min_box_bars, min(max_box_bars, len(window)) + 1):
        box = window[-box_len:]
        box_top = max(b.high for b in box)
        box_bottom = min(b.close for b in box)
        if box_top <= 0:
            continue
        depth_pct = (box_top - box_bottom) / box_top * 100.0
        if depth_pct > 15.0 or depth_pct < 1.0:
            continue

        # No new high during box (except marginal wick tolerance)
        interior = box[:-1] if len(box) > 1 else box
        if interior and max(b.high for b in interior) > box_top * 1.002:
            continue

        box_vol = sum(b.volume for b in box) / len(box)
        last = bars[-1]
        price_break = last.close > box_top
        vol_break = last.volume >= max(box_vol * 1.5, vol_avg_20 * 1.2)
        confirmed = price_break and vol_break
        extension_pct = (last.close - box_top) / box_top * 100.0 if box_top > 0 else 99.0
        if extension_pct > 5.0 and not confirmed:
            continue

        conf = 0.45
        if depth_pct <= 10.0:
            conf += 0.15
        if confirmed:
            conf += 0.25
        if vol_break:
            conf += 0.10
        conf = min(conf, 0.95)

        if conf > best_conf:
            best_conf = conf
            best = PatternMatch(
                pattern_name="Darvas Box",
                confirmed=confirmed,
                volume_confirmed=vol_break,
                pivot_price=round(box_top, 2),
                confidence=round(conf, 3),
                vcp_contractions=0,
                # base_depth_pct is a 0-1 FRACTION on this model (see vcp.py,
                # flat_base.py, tight_flag.py: depth_pct = (high-low)/high,
                # no *100) — risk.py._compute_base_height multiplies it
                # directly by pivot_price. depth_pct above is 0-100 (used for
                # this function's own %-scale thresholds), so divide by 100
                # here to match the shared convention. Do not remove this
                # division without also updating risk.py.
                base_depth_pct=round(depth_pct / 100.0, 4),
                description=(
                    f"Darvas box {box_len}d depth {depth_pct:.1f}% "
                    f"top ${box_top:.2f} bottom ${box_bottom:.2f}."
                ),
            )

    return best
