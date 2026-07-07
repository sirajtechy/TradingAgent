"""Buyable Gap-Up (BGU) — gap continuation with volume (Morales/Kacher style)."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from ..models import OHLCVBar, PatternMatch


def _gap_pct(bars: List[OHLCVBar]) -> Optional[float]:
    if len(bars) < 2:
        return None
    prev = bars[-2].close
    if prev <= 0:
        return None
    return round((bars[-1].open - prev) / prev * 100.0, 2)


def detect_buyable_gap_up(
    bars: List[OHLCVBar],
    vol_avg_20: float,
    *,
    min_gap_pct: float = 3.0,
    min_vol_mult: float = 2.0,
) -> Dict[str, Any]:
    """Gap up with volume confirmation; close in upper half of bar range."""
    if len(bars) < 2 or vol_avg_20 <= 0:
        return {"confirmed": False, "reason": "insufficient_data"}

    gp = _gap_pct(bars)
    if gp is None or gp < min_gap_pct:
        return {"confirmed": False, "reason": "gap_too_small", "gap_pct": gp}

    last = bars[-1]
    rng = last.high - last.low
    if rng <= 0:
        return {"confirmed": False, "reason": "zero_range"}

    upper_half = (last.close - last.low) / rng >= 0.5
    vol_ok = last.volume >= vol_avg_20 * min_vol_mult
    confirmed = upper_half and vol_ok
    return {
        "confirmed": confirmed,
        "gap_pct": gp,
        "volume_ratio": round(last.volume / vol_avg_20, 2),
        "upper_half_hold": upper_half,
    }


def _detect_buyable_gap_up_pattern(
    bars: List[OHLCVBar],
    vol_avg_20: float,
) -> Optional[PatternMatch]:
    sig = detect_buyable_gap_up(bars, vol_avg_20)
    if not sig.get("confirmed"):
        return None
    last = bars[-1]
    gp = sig.get("gap_pct") or 0.0
    conf = min(0.55 + gp / 20.0, 0.88)
    return PatternMatch(
        pattern_name="Buyable Gap-Up",
        confirmed=True,
        volume_confirmed=True,
        pivot_price=round(last.open, 2),
        confidence=round(conf, 3),
        vcp_contractions=0,
        base_depth_pct=0.0,
        description=f"Buyable gap-up +{gp:.1f}% on {sig.get('volume_ratio')}× volume.",
    )
