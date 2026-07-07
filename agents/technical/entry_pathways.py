"""
entry_pathways.py — Alternate entry paths beyond standard Phoenix trend continuation.

Paths are recorded on ``phoenix_result`` for backtest recall and dashboard audit:
  - recovery_upgrade (post-correction reclaim)
  - weekly_impulse (Elder first green after pullback + above weekly 13-EMA)
  - darvas_breakout, pocket_pivot, buyable_gap_up, td9_setup (Sprint 2/4)
"""

from __future__ import annotations

from copy import deepcopy
from typing import Any, Dict, Optional

from agents.phoenix.models import PhoenixSnapshot

from agents.strategies.elder.impulse import compute_elder_impulse_from_snapshot

_PATTERN_PATHS = {
    "Darvas Box": "darvas_breakout",
    "Pocket Pivot": "pocket_pivot",
    "Buyable Gap-Up": "buyable_gap_up",
}


def _maybe_upgrade_avoid(
    result: Dict[str, Any],
    *,
    path: str,
    mode: str,
    note: str,
) -> tuple[Dict[str, Any], str]:
    raw = str(result.get("signal") or "AVOID").upper()
    if raw == "AVOID" and str(result.get("phoenix_entry_mode") or "standard") == "standard":
        result["signal"] = "WATCH"
        result["phoenix_entry_mode"] = mode
        notes = list(result.get("warnings") or [])
        notes.append(note)
        result["warnings"] = notes
        return result, mode
    return result, str(result.get("phoenix_entry_mode") or mode)


def apply_entry_pathways(
    phoenix_result: Dict[str, Any],
    layers: Dict[str, Dict[str, Any]],
    snapshot: Optional[PhoenixSnapshot] = None,
    spy_snapshot: Optional[PhoenixSnapshot] = None,
) -> Dict[str, Any]:
    """
    Tag provenance and optionally upgrade AVOID → WATCH for alternate pathways.

    Runs after strategy layers so Elder subscores are available; also computes
    impulse from snapshot when the elder layer did not run.
    """
    if not isinstance(phoenix_result, dict):
        return phoenix_result

    result = deepcopy(phoenix_result)
    paths: list[str] = []

    mode = str(result.get("phoenix_entry_mode") or "standard")
    if mode == "recovery_upgrade":
        paths.append("recovery_upgrade")

    elder = layers.get("elder") or {}
    elder_sub = dict(elder.get("subscores") or {})
    if not elder_sub and snapshot is not None:
        computed = compute_elder_impulse_from_snapshot(snapshot, spy_snapshot)
        if computed:
            elder_sub = computed

    if elder_sub:
        result["elder_impulse"] = elder_sub

    weekly = str(elder_sub.get("weekly_impulse") or "BLUE").upper()
    daily = str(elder_sub.get("daily_impulse") or "BLUE").upper()
    price_above = bool(elder_sub.get("price_above_weekly_ema13"))
    rs_new_high = bool(elder_sub.get("rs_line_new_high"))

    first_green = bool(elder_sub.get("first_green_after_pullback"))
    weekly_impulse_ok = (
        first_green
        and price_above
        and daily != "RED"
    )
    if rs_new_high and first_green:
        weekly_impulse_ok = True

    if weekly_impulse_ok:
        paths.append("weekly_impulse")
        raw = str(result.get("signal") or "AVOID").upper()
        if raw == "AVOID" and mode == "standard":
            result["signal"] = "WATCH"
            result["phoenix_entry_mode"] = "weekly_impulse"
            notes = list(result.get("warnings") or [])
            notes.append(
                "Phoenix upgraded AVOID → WATCH via Elder first green after pullback (+ above weekly 13-EMA)."
            )
            result["warnings"] = notes
            mode = "weekly_impulse"

    if rs_new_high and "rs_line_new_high" not in paths:
        paths.append("rs_line_new_high")

    pattern = result.get("pattern") or {}
    pat_name = str(pattern.get("pattern_name") or "")
    pat_confirmed = bool(pattern.get("confirmed"))
    path_key = _PATTERN_PATHS.get(pat_name)
    if path_key and pat_confirmed and path_key not in paths:
        paths.append(path_key)
        result, mode = _maybe_upgrade_avoid(
            result,
            path=path_key,
            mode=path_key,
            note=f"Phoenix upgraded AVOID → WATCH via {pat_name} pattern.",
        )

    sup = result.get("supplemental_patterns") or {}
    pp = sup.get("pocket_pivot") or {}
    if pp.get("confirmed") and "pocket_pivot" not in paths:
        paths.append("pocket_pivot")
        result, mode = _maybe_upgrade_avoid(
            result,
            path="pocket_pivot",
            mode="pocket_pivot",
            note="Phoenix upgraded AVOID → WATCH via pocket pivot volume signal.",
        )

    bgu = sup.get("buyable_gap_up") or {}
    if bgu.get("confirmed") and "buyable_gap_up" not in paths:
        paths.append("buyable_gap_up")
        result, mode = _maybe_upgrade_avoid(
            result,
            path="buyable_gap_up",
            mode="buyable_gap_up",
            note="Phoenix upgraded AVOID → WATCH via buyable gap-up.",
        )

    td9 = sup.get("td9_buy_setup") or {}
    if td9.get("confirmed") and "td9_setup" not in paths:
        paths.append("td9_setup")

    result["phoenix_entry_paths"] = paths
    result.setdefault("phoenix_entry_mode", mode)
    return result
