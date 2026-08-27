"""Tests for Trading Desk market-state derivation and signal track record."""

import json
from datetime import date, timedelta

from pipelines.desk import derive_market_state, signal_track_record


def test_confirmed_uptrend():
    r = derive_market_state(True, True)
    assert r["state"] == "confirmed_uptrend"
    assert r["exposure_pct"] == 100
    assert r["light"] == "green"


def test_under_pressure():
    r = derive_market_state(True, False)
    assert r["state"] == "under_pressure"
    assert r["exposure_pct"] == 50
    assert r["light"] == "yellow"


def test_correction():
    r = derive_market_state(False, False)
    assert r["state"] == "correction"
    assert r["exposure_pct"] == 0
    assert r["light"] == "red"


def test_signal_track_record_full_confusion_matrix(tmp_path):
    """
    phoenix_buy tier over 4 tickers: 1 TP (BUY + hit), 1 FP (BUY + miss),
    1 FN (not-BUY + hit), 1 TN (not-BUY + miss). Every scanned ticker counts,
    not just the flagged ones — this is what makes recall computable.
    """
    sig_date = (date.today() - timedelta(days=30)).isoformat()
    run_dir = tmp_path / f"unified_master_{sig_date}"
    run_dir.mkdir()
    doc = {
        "manifest": {"signal_date": sig_date, "eval_days": 15},
        "tickers": {
            # phoenix_buy/phoenix_buy_watch are derived from phoenix_score
            # against live PhoenixSettings thresholds, not the frozen
            # phoenix_signal string — score 80 is BUY under any threshold
            # tried so far (65/70), score 20 is AVOID under any of them.
            "AAA": {"phoenix_score": 80, "technical_signal": "bullish", "target_hit": True},
            "BBB": {"phoenix_score": 80, "technical_signal": "bullish", "target_hit": False},
            "CCC": {"phoenix_score": 20, "technical_signal": "neutral", "target_hit": True},
            "DDD": {"phoenix_score": 20, "technical_signal": "neutral", "target_hit": False},
        },
    }
    (run_dir / "master_pilot.json").write_text(json.dumps(doc), encoding="utf-8")

    result = signal_track_record(runs_dir=tmp_path)

    assert result["runs"] == 1
    phoenix_buy = result["tiers"]["phoenix_buy"]
    assert phoenix_buy == {
        "tp": 1,
        "fp": 1,
        "tn": 1,
        "fn": 1,
        "n": 2,
        "precision_pct": 50.0,
        "recall_pct": 50.0,
        "f1_pct": 50.0,
        "specificity_pct": 50.0,
    }
    # Every scanned ticker must be accounted for exactly once.
    assert sum(phoenix_buy[k] for k in ("tp", "fp", "tn", "fn")) == 4


def test_signal_track_record_skips_immature_runs(tmp_path):
    sig_date = date.today().isoformat()  # today: 15-day eval window hasn't elapsed
    run_dir = tmp_path / f"unified_master_{sig_date}"
    run_dir.mkdir()
    doc = {
        "manifest": {"signal_date": sig_date, "eval_days": 15},
        "tickers": {"AAA": {"phoenix_score": 80, "target_hit": True}},
    }
    (run_dir / "master_pilot.json").write_text(json.dumps(doc), encoding="utf-8")

    result = signal_track_record(runs_dir=tmp_path)

    assert result["runs"] == 0
    assert result["runs_skipped_immature"] == 1
