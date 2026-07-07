"""Pocket Pivot — institutional accumulation day (William O'Neil / Gil Morales)."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from ..models import OHLCVBar, PatternMatch


def detect_pocket_pivot(bars: List[OHLCVBar], *, lookback: int = 10) -> Dict[str, Any]:
    """
    Up-day volume exceeds the maximum down-day volume over the prior ``lookback`` sessions.
    Returns dict with ``confirmed`` bool (for supplemental / entry pathways).
    """
    if len(bars) < lookback + 2:
        return {"confirmed": False, "reason": "insufficient_bars"}

    last = bars[-1]
    if last.close <= last.open:
        return {"confirmed": False, "reason": "not_up_day"}

    prior = bars[-(lookback + 1) : -1]
    down_vols = [b.volume for b in prior if b.close < b.open]
    if not down_vols:
        return {"confirmed": False, "reason": "no_down_days_in_window"}

    max_down_vol = max(down_vols)
    confirmed = last.volume > max_down_vol and last.volume > 0
    return {
        "confirmed": confirmed,
        "volume": last.volume,
        "max_down_volume": max_down_vol,
        "ratio": round(last.volume / max_down_vol, 2) if max_down_vol > 0 else None,
    }


def _detect_pocket_pivot_pattern(
    bars: List[OHLCVBar],
    vol_avg_20: float,
) -> Optional[PatternMatch]:
    """PatternMatch wrapper when pocket pivot fires on the as-of bar."""
    sig = detect_pocket_pivot(bars)
    if not sig.get("confirmed"):
        return None
    last = bars[-1]
    vol_ok = last.volume >= vol_avg_20 * 1.2 if vol_avg_20 > 0 else True
    return PatternMatch(
        pattern_name="Pocket Pivot",
        confirmed=True,
        volume_confirmed=vol_ok,
        pivot_price=round(last.close, 2),
        confidence=0.72 if vol_ok else 0.58,
        vcp_contractions=0,
        base_depth_pct=0.0,
        description="Pocket pivot: up-day volume exceeded all down-day volume in last 10 sessions.",
    )
