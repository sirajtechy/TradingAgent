"""Tests for Trading Desk planner and exit rules."""

from pipelines.desk_planner import evaluate_exit


def test_exit_stop_breach():
    pos = {"entry_price": 100, "stop_price": 95, "target_price": 110, "entry_date": "2026-07-01"}
    r = evaluate_exit(pos, 94.5)
    assert r["action"] == "exit_stop"
    assert r["urgency"] == "high"


def test_exit_target_hit():
    pos = {"entry_price": 100, "stop_price": 95, "target_price": 110, "entry_date": "2026-07-01"}
    r = evaluate_exit(pos, 111)
    assert r["action"] == "exit_target"


def test_exit_trim_at_2r():
    pos = {"entry_price": 100, "stop_price": 95, "target_price": 120, "entry_date": "2026-07-01"}
    r = evaluate_exit(pos, 110)
    assert r["action"] == "trim_half"
