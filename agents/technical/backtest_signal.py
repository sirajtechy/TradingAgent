"""Backtest-only signal mapping (separate from live enrichment gate).

Live trading uses ``derive_technical_signal`` + PASS enrichment.
Historical evaluation can use looser profiles to measure Phoenix/strategy recall vs target-hit.
"""

from __future__ import annotations

from typing import Any, Dict, Optional

from .fusion import TechnicalFusion, derive_technical_signal

# enrichment_strict — parity with live Technical Agent (current default)
# phoenix_watch_bull — BUY/WATCH → bullish (captures WATCH winners; AVOID still bearish)
# phoenix_recall — BUY/WATCH → bullish, AVOID → neutral (FN=0 on bearish; missed TP on AVOID winners)
# technical_recall — full stack: enrichment, entry pathways, strategy triggers, RS leadership
# phoenix_buy_only — only Phoenix BUY → bullish

BACKTEST_SIGNAL_PROFILES = frozenset(
    {
        "enrichment_strict",
        "phoenix_watch_bull",
        "phoenix_recall",
        "technical_recall",
        "phoenix_buy_only",
    }
)

_ENTRY_PATH_MODES = frozenset({
    "recovery_upgrade",
    "weekly_impulse",
    "darvas_breakout",
    "pocket_pivot",
    "buyable_gap_up",
    "td9_setup",
})

_SUPPLEMENTAL_BULLISH = frozenset({"pocket_pivot", "buyable_gap_up", "td9_setup", "darvas_breakout"})


def _elder_first_green(elder_sub: Dict[str, Any]) -> bool:
    return bool(elder_sub.get("first_green_after_pullback"))


def _strategy_oracle_bullish(layers: Optional[Dict[str, Dict[str, Any]]]) -> bool:
    """Any strategy entry_trigger with regime or Elder first-green after pullback."""
    if not layers:
        return False
    elder_sub = (layers.get("elder") or {}).get("subscores") or {}
    elder_first = _elder_first_green(elder_sub)
    for sid, layer in layers.items():
        if sid == "elder":
            if layer.get("entry_trigger"):
                return True
            continue
        if not layer.get("entry_trigger"):
            continue
        if layer.get("regime_ok") or elder_first:
            return True
    return False


def derive_backtest_signal(
    phoenix: Dict[str, Any],
    fusion: TechnicalFusion,
    *,
    profile: str = "enrichment_strict",
    layers: Optional[Dict[str, Dict[str, Any]]] = None,
) -> str:
    """Map Phoenix + fusion (+ optional strategy layers) to bullish/bearish/neutral."""
    prof = (profile or "enrichment_strict").strip().lower()
    if prof not in BACKTEST_SIGNAL_PROFILES:
        prof = "enrichment_strict"

    if prof == "enrichment_strict":
        return derive_technical_signal(phoenix, fusion)

    px = str(phoenix.get("signal") or "AVOID").upper()
    mode = str(phoenix.get("phoenix_entry_mode") or "standard")
    paths = phoenix.get("phoenix_entry_paths") or []

    if prof == "phoenix_buy_only":
        if px == "BUY":
            return "bullish"
        if px == "AVOID":
            return "bearish"
        return "neutral"

    if prof == "phoenix_watch_bull":
        if px in ("BUY", "WATCH"):
            return "bullish"
        if px == "AVOID":
            return "bearish"
        return "neutral"

    if prof == "phoenix_recall":
        if px in ("BUY", "WATCH"):
            return "bullish"
        return "neutral"

    if prof == "technical_recall":
        if fusion.pass_enrichment:
            return "bullish"
        if mode in _ENTRY_PATH_MODES or any(p in paths for p in _SUPPLEMENTAL_BULLISH):
            return "bullish"
        if "weekly_impulse" in paths or "recovery_upgrade" in paths or "rs_line_new_high" in paths:
            return "bullish"
        if px in ("BUY", "WATCH"):
            return "bullish"
        elder_sub = (phoenix.get("elder_impulse") or (layers or {}).get("elder", {}).get("subscores") or {})
        if elder_sub.get("rs_line_new_high") and _elder_first_green(elder_sub):
            return "bullish"
        sup = phoenix.get("supplemental_patterns") or {}
        if sup.get("pocket_pivot", {}).get("confirmed"):
            return "bullish"
        if sup.get("buyable_gap_up", {}).get("confirmed"):
            return "bullish"
        if sup.get("td9_buy_setup", {}).get("confirmed"):
            return "bullish"
        pat = (phoenix.get("pattern") or {}).get("pattern_name") or ""
        if pat in ("Darvas Box", "Pocket Pivot", "Buyable Gap-Up"):
            return "bullish"
        if _strategy_oracle_bullish(layers):
            return "bullish"
        return "neutral"

    return derive_technical_signal(phoenix, fusion)
