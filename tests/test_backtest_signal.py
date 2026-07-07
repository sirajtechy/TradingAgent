"""Tests for backtest signal profiles."""

from __future__ import annotations

from agents.technical.backtest_signal import derive_backtest_signal
from agents.technical.fusion import build_technical_fusion
from tests.test_technical_agent import _layer, _phoenix


def _fusion_for(phoenix: dict) -> object:
    layers = {sid: _layer(sid) for sid in ("minervini", "moglen", "breitstein", "mcintosh")}
    return build_technical_fusion(phoenix, layers)


def test_phoenix_recall_watch_is_bullish():
    px = _phoenix(signal="WATCH", hard_pass=True)
    assert derive_backtest_signal(px, _fusion_for(px), profile="phoenix_recall") == "bullish"


def test_phoenix_recall_avoid_is_neutral_not_bearish():
    px = _phoenix(signal="AVOID", hard_pass=False)
    assert derive_backtest_signal(px, _fusion_for(px), profile="phoenix_recall") == "neutral"


def test_enrichment_strict_needs_pass():
    px = _phoenix(signal="WATCH", hard_pass=True)
    fusion = build_technical_fusion(
        px,
        {
            "minervini": _layer("minervini", entry_trigger=False),
            "moglen": _layer("moglen", entry_trigger=False, signal="bearish"),
            "breitstein": _layer("breitstein", entry_trigger=False, signal="bearish"),
            "mcintosh": _layer("mcintosh", entry_trigger=False, signal="bearish"),
        },
    )
    assert derive_backtest_signal(px, fusion, profile="enrichment_strict") == "neutral"


def test_technical_recall_weekly_impulse_path():
    px = _phoenix(signal="WATCH", hard_pass=False)
    px["phoenix_entry_mode"] = "weekly_impulse"
    px["phoenix_entry_paths"] = ["weekly_impulse"]
    fusion = build_technical_fusion(
        px,
        {"elder": _layer("elder", entry_trigger=True, signal="bullish")},
    )
    assert (
        derive_backtest_signal(
            px,
            fusion,
            profile="technical_recall",
            layers={"elder": _layer("elder", entry_trigger=True)},
        )
        == "bullish"
    )


def test_technical_recall_strategy_oracle():
    px = _phoenix(signal="AVOID", hard_pass=False)
    layers = {
        "moglen": {
            **_layer("moglen", entry_trigger=True, signal="bullish"),
            "regime_ok": True,
        },
        "elder": {
            "subscores": {
                "weekly_impulse": "GREEN",
                "first_green_after_pullback": True,
            },
        },
    }
    fusion = build_technical_fusion(px, layers)
    assert derive_backtest_signal(px, fusion, profile="technical_recall", layers=layers) == "bullish"
