"""Tests for the per-ticker tier breakdown behind the lake confusion matrix."""

import json
from datetime import date, timedelta

from pipelines.desk import build_lake_tier_breakdown


def _write_run(tmp_path, signal_date, tickers, eval_days=18):
    d = tmp_path / f"unified_master_{signal_date}"
    d.mkdir()
    doc = {"manifest": {"signal_date": signal_date, "eval_days": eval_days}, "tickers": tickers}
    (d / "master_pilot.json").write_text(json.dumps(doc), encoding="utf-8")


def _mature_date(days_ago=100):
    return (date.today() - timedelta(days=days_ago)).isoformat()


def _row(phoenix_signal, hit, technical_signal="neutral", sector="Industrials"):
    # phoenix_buy/phoenix_buy_watch are derived from phoenix_score against
    # live PhoenixSettings thresholds now, not this label — pick scores that
    # land unambiguously on the intended side under any threshold we've used
    # (buy 65/70, watch 40).
    score = {"BUY": 80, "WATCH": 45, "AVOID": 20}[phoenix_signal]
    return {
        "phoenix_signal": phoenix_signal,
        "phoenix_score": score,
        "technical_signal": technical_signal,
        "target_hit": hit,
        "sector": sector,
        "entry_price": 100.0,
    }


def test_breakdown_classifies_all_four_buckets(tmp_path):
    sig = _mature_date()
    _write_run(tmp_path, sig, {
        "TP1": _row("BUY", True),
        "FP1": _row("BUY", False),
        "FN1": _row("AVOID", True),
        "TN1": _row("AVOID", False),
    })
    out = build_lake_tier_breakdown(tier="phoenix_buy", runs_dir=tmp_path)
    assert out["ok"] is True
    by_ticker = {r["ticker"]: r["classification"] for r in out["rows"]}
    assert by_ticker == {"TP1": "tp", "FP1": "fp", "FN1": "fn", "TN1": "tn"}


def test_breakdown_filters_by_classification(tmp_path):
    sig = _mature_date()
    _write_run(tmp_path, sig, {
        "TP1": _row("BUY", True),
        "FP1": _row("BUY", False),
    })
    out = build_lake_tier_breakdown(tier="phoenix_buy", classification="fp", runs_dir=tmp_path)
    assert out["total_rows"] == 1
    assert out["rows"][0]["ticker"] == "FP1"


def test_breakdown_filters_by_signal_date(tmp_path):
    d1, d2 = _mature_date(100), _mature_date(50)
    _write_run(tmp_path, d1, {"AAA": _row("BUY", True)})
    _write_run(tmp_path, d2, {"BBB": _row("BUY", True)})
    out = build_lake_tier_breakdown(tier="phoenix_buy", signal_date=d1, runs_dir=tmp_path)
    assert out["dates_scanned"] == 1
    assert {r["ticker"] for r in out["rows"]} == {"AAA"}


def test_breakdown_skips_immature_runs(tmp_path):
    today_sig = date.today().isoformat()
    _write_run(tmp_path, today_sig, {"AAA": _row("BUY", True)})
    out = build_lake_tier_breakdown(tier="phoenix_buy", runs_dir=tmp_path)
    assert out["runs_skipped_immature"] == 1
    assert out["total_rows"] == 0


def test_breakdown_rejects_unknown_tier(tmp_path):
    out = build_lake_tier_breakdown(tier="not_a_tier", runs_dir=tmp_path)
    assert out["ok"] is False


def test_breakdown_technical_bullish_tier(tmp_path):
    sig = _mature_date()
    _write_run(tmp_path, sig, {
        "AAA": _row("AVOID", True, technical_signal="bullish"),  # TP for technical_bullish
        "BBB": _row("AVOID", False, technical_signal="neutral"),  # TN
    })
    out = build_lake_tier_breakdown(tier="technical_bullish", runs_dir=tmp_path)
    by_ticker = {r["ticker"]: r["classification"] for r in out["rows"]}
    assert by_ticker == {"AAA": "tp", "BBB": "tn"}
