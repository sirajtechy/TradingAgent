"""Supplemental pattern detectors attached after primary Phoenix pattern."""

from __future__ import annotations

from copy import deepcopy
from typing import Any, Dict

from agents.phoenix.models import PhoenixSnapshot
from agents.phoenix.patterns.gap_up import detect_buyable_gap_up
from agents.phoenix.patterns.pocket_pivot import detect_pocket_pivot
from agents.strategies.common.mcclellan import mcclellan_from_snapshot
from agents.strategies.common.td_sequential import detect_td_buy_setup


def attach_supplemental_patterns(
    phoenix_result: Dict[str, Any],
    snapshot: PhoenixSnapshot | None,
    spy_snapshot: PhoenixSnapshot | None = None,
) -> Dict[str, Any]:
    """Add pocket pivot, BGU, TD9, and McClellan breadth to Phoenix export."""
    if not isinstance(phoenix_result, dict) or snapshot is None:
        return phoenix_result

    bars = getattr(snapshot, "bars", None) or []
    if not bars:
        return phoenix_result

    result = deepcopy(phoenix_result)
    vol = getattr(snapshot, "vol_avg_20", 0.0) or 0.0

    result["supplemental_patterns"] = {
        "pocket_pivot": detect_pocket_pivot(bars),
        "buyable_gap_up": detect_buyable_gap_up(bars, vol) if vol > 0 else {"confirmed": False},
        "td9_buy_setup": detect_td_buy_setup(bars),
    }
    result["mcclellan"] = mcclellan_from_snapshot(spy_snapshot)
    return result
