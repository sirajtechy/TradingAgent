"""Tests for the lake threshold sweep + expectancy tool."""

import json

from pipelines.lake_sweep import sweep_lake_thresholds


def _write_run(tmp_path, signal_date, tickers):
    d = tmp_path / f"unified_master_{signal_date}"
    d.mkdir()
    doc = {"manifest": {"signal_date": signal_date, "eval_days": 18}, "tickers": tickers}
    (d / "master_pilot.json").write_text(json.dumps(doc), encoding="utf-8")


def _row(score, hit, entry=100.0, exit_p=None, stop=95.0, target=112.0):
    return {
        "phoenix_score": score,
        "target_hit": hit,
        "entry_price": entry,
        "exit_price": exit_p if exit_p is not None else (target if hit else 97.0),
        "stop_price": stop,
        "target_t1": target,
    }


def test_sweep_confusion_and_expectancy(tmp_path):
    _write_run(tmp_path, "2024-03-01", {
        "AAA": _row(80, True),    # TP at threshold<=80: +12% win
        "BBB": _row(60, False),   # FP at threshold<=60: exit 97 -> -3%
        "CCC": _row(45, True),    # TP only at threshold<=45
        "DDD": _row(30, False),   # TN at every default threshold (>=40)
    })
    out = sweep_lake_thresholds(runs_dir=tmp_path, thresholds=[50, 70])
    combined = out["splits"]["combined"]
    assert combined["rows"] == 4
    assert combined["base_rate_pct"] == 50.0

    at50 = next(m for m in combined["by_threshold"] if m["threshold"] == 50)
    assert (at50["tp"], at50["fp"], at50["fn"], at50["tn"]) == (1, 1, 1, 1)
    assert at50["precision_pct"] == 50.0
    # expectancy: mean(+12%, -3%) = +4.5%
    assert at50["expectancy_pct_per_signal"] == 4.5

    # At 70: AAA(80,hit)=TP; BBB(60,miss)=TN; CCC(45,hit)=FN; DDD(30,miss)=TN
    at70 = next(m for m in combined["by_threshold"] if m["threshold"] == 70)
    assert (at70["tp"], at70["fp"], at70["fn"], at70["tn"]) == (1, 0, 1, 2)
    assert at70["precision_pct"] == 100.0
    assert at70["expectancy_pct_per_signal"] == 12.0


def test_sweep_loss_floored_at_stop(tmp_path):
    # exit crashed -20% but stop at -5% floors the modeled loss
    _write_run(tmp_path, "2024-05-01", {
        "AAA": _row(75, False, entry=100.0, exit_p=80.0, stop=95.0),
    })
    out = sweep_lake_thresholds(runs_dir=tmp_path, thresholds=[70])
    m = out["splits"]["combined"]["by_threshold"][0]
    assert m["avg_loss_pct"] == -5.0


def test_sweep_splits_by_year(tmp_path):
    _write_run(tmp_path, "2024-03-01", {"AAA": _row(75, True)})
    _write_run(tmp_path, "2025-03-03", {"BBB": _row(75, False)})
    out = sweep_lake_thresholds(runs_dir=tmp_path, thresholds=[70])
    assert out["splits"]["calibration_2024"]["rows"] == 1
    assert out["splits"]["validation_2025"]["rows"] == 1
    assert out["splits"]["combined"]["rows"] == 2


def test_sweep_empty_lake_is_honest(tmp_path):
    out = sweep_lake_thresholds(runs_dir=tmp_path, thresholds=[70])
    assert out["rows_total"] == 0
    assert out["splits"]["combined"]["base_rate_pct"] is None
