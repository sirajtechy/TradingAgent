"""McClellan Oscillator proxy from index up/down days (S-05)."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from agents.phoenix.models import OHLCVBar, PhoenixSnapshot

from .features import snapshot_bars


def _ema(values: List[float], period: int) -> List[float]:
    if not values or period <= 0:
        return []
    k = 2.0 / (period + 1)
    out = [values[0]]
    for v in values[1:]:
        out.append(v * k + out[-1] * (1 - k))
    return out


def mcclellan_from_bars(bars: List[OHLCVBar]) -> Dict[str, Any]:
    """
    Breadth proxy: net advances (±1 per session) smoothed as 19/39 EMA spread.
    No external A/D line feed required.
    """
    if len(bars) < 45:
        return {
            "oscillator": None,
            "supportive": False,
            "reason": "insufficient_bars",
        }

    net: List[float] = []
    for i in range(1, len(bars)):
        net.append(1.0 if bars[i].close > bars[i - 1].close else -1.0)

    fast = _ema(net, 19)
    slow = _ema(net, 39)
    n = min(len(fast), len(slow))
    if n < 2:
        return {"oscillator": None, "supportive": False, "reason": "ema_failed"}

    osc = fast[-1] - slow[-1]
    prior = fast[-2] - slow[-2]
    supportive = osc > prior or osc > 0
    return {
        "oscillator": round(osc, 4),
        "prior_oscillator": round(prior, 4),
        "supportive": supportive,
        "reason": "ok",
    }


def mcclellan_from_snapshot(snapshot: Optional[PhoenixSnapshot]) -> Dict[str, Any]:
    bars = snapshot_bars(snapshot)
    return mcclellan_from_bars(bars)
