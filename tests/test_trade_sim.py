"""Trade simulator + expectancy report — synthetic OHLC, no network."""

from __future__ import annotations

from datetime import date, timedelta
from typing import Dict, List, Optional, Sequence, Tuple

import pandas as pd
import pytest

from core.evaluation.expectancy import (
    build_expectancy_report,
    core_stats,
    equity_curve,
    format_report_text,
    score_bucket,
    verdict,
)
from core.evaluation.trade_sim import (
    EXIT_NO_DATA,
    EXIT_STOP,
    EXIT_TARGET,
    EXIT_TIME,
    ExecutionAssumptions,
    simulate_trade,
)

SIG = date(2026, 3, 2)  # Monday
NO_SLIP = ExecutionAssumptions(slippage_bps=0.0)


def _bars(rows: Sequence[Tuple[float, float, float, float]], start: date = SIG) -> pd.DataFrame:
    """rows[0] is the signal-day bar; subsequent rows are consecutive weekdays."""
    idx: List[pd.Timestamp] = []
    d = start
    while len(idx) < len(rows):
        if d.weekday() < 5:
            idx.append(pd.Timestamp(d))
        d += timedelta(days=1)
    return pd.DataFrame(rows, columns=["Open", "High", "Low", "Close"], index=idx)


def _sim(bars: Optional[pd.DataFrame], stop=95.0, target=110.0, a: ExecutionAssumptions = NO_SLIP, **kw):
    return simulate_trade(
        ticker="tst",
        signal_date=SIG,
        bars=bars,
        signal_close=100.0,
        stop_price=stop,
        target_price=target,
        assumptions=a,
        **kw,
    )


# ── exits ────────────────────────────────────────────────────────────────────


def test_target_hit_intrabar():
    bars = _bars([(99, 101, 98, 100), (100, 103, 99, 102), (102, 111, 101, 109)])
    o = _sim(bars)
    assert o.ticker == "TST"
    assert o.exit_reason == EXIT_TARGET
    assert o.entry_date == "2026-03-03" and o.entry_price == 100.0
    assert o.exit_date == "2026-03-04" and o.exit_price == 110.0
    assert o.return_pct == pytest.approx(10.0)
    assert o.r_multiple == pytest.approx(2.0)
    assert o.risk_pct == pytest.approx(5.0)
    assert o.bars_held == 2 and o.holding_days == 1
    assert o.stop_source == "phoenix" and o.target_source == "phoenix"
    assert o.error is None


def test_stop_hit_intrabar():
    bars = _bars([(99, 101, 98, 100), (100, 103, 99, 102), (101, 102, 94, 96)])
    o = _sim(bars)
    assert o.exit_reason == EXIT_STOP
    assert o.exit_price == 95.0
    assert o.return_pct == pytest.approx(-5.0)
    assert o.r_multiple == pytest.approx(-1.0)
    assert o.mae_pct == pytest.approx(-6.0)


def test_time_exit_at_window_close():
    rows = [(99, 101, 98, 100)] + [(100, 102, 99, 101)] * 12
    bars = _bars(rows)
    o = _sim(bars, a=ExecutionAssumptions(slippage_bps=0.0, max_holding_days=15))
    assert o.exit_reason == EXIT_TIME
    assert o.exit_price == 101.0
    assert o.return_pct == pytest.approx(1.0)
    assert o.bars_held == 12  # 15 calendar days from Tue 03-03 → through Wed 03-18
    assert o.exit_date == "2026-03-18"


def test_time_exit_ignores_bars_beyond_deadline():
    rows = [(99, 101, 98, 100)] + [(100, 102, 99, 101)] * 12 + [(101, 130, 100, 129)]
    o = _sim(_bars(rows), a=ExecutionAssumptions(slippage_bps=0.0, max_holding_days=15))
    assert o.exit_reason == EXIT_TIME
    assert o.exit_price == 101.0


def test_gap_through_stop_fills_at_open():
    bars = _bars([(99, 101, 98, 100), (100, 103, 99, 102), (90, 92, 88, 91)])
    o = _sim(bars)
    assert o.exit_reason == EXIT_STOP
    assert o.exit_price == 90.0
    assert o.r_multiple == pytest.approx(-2.0)


def test_gap_through_target_fills_at_open():
    bars = _bars([(99, 101, 98, 100), (100, 103, 99, 102), (115, 118, 114, 117)])
    o = _sim(bars)
    assert o.exit_reason == EXIT_TARGET
    assert o.exit_price == 115.0
    assert o.r_multiple == pytest.approx(3.0)


def test_same_bar_ambiguity_defaults_to_stop():
    bars = _bars([(99, 101, 98, 100), (100, 103, 99, 102), (101, 112, 94, 100)])
    o = _sim(bars)
    assert o.exit_reason == EXIT_STOP and o.exit_price == 95.0


def test_same_bar_ambiguity_target_priority():
    bars = _bars([(99, 101, 98, 100), (100, 103, 99, 102), (101, 112, 94, 100)])
    o = _sim(bars, a=ExecutionAssumptions(slippage_bps=0.0, same_bar_priority=EXIT_TARGET))
    assert o.exit_reason == EXIT_TARGET and o.exit_price == 110.0


def test_entry_bar_stop_hit_after_open_still_counts():
    # Entered at 100 on the open; the same bar then sells off through the stop.
    bars = _bars([(99, 101, 98, 100), (100, 101, 93, 94)])
    o = _sim(bars)
    assert o.exit_reason == EXIT_STOP and o.exit_price == 95.0 and o.bars_held == 1


def test_no_lookahead_signal_day_bar_never_exits():
    # The signal-day bar itself smashes both levels but must be ignored.
    bars = _bars([(99, 130, 80, 100), (100, 102, 99, 101), (101, 102, 100, 101)])
    o = _sim(bars, a=ExecutionAssumptions(slippage_bps=0.0, max_holding_days=3))
    assert o.exit_reason == EXIT_TIME
    assert o.mfe_pct == pytest.approx(2.0)
    assert o.mae_pct == pytest.approx(-1.0)


# ── costs ────────────────────────────────────────────────────────────────────


def test_slippage_is_adverse_on_both_sides():
    bars = _bars([(99, 101, 98, 100), (100, 103, 99, 102), (102, 111, 101, 109)])
    o = _sim(bars, a=ExecutionAssumptions(slippage_bps=100.0))  # 1% each side
    assert o.entry_price == pytest.approx(101.0)
    assert o.exit_price == pytest.approx(108.9)
    assert o.return_pct == pytest.approx((108.9 - 101.0) / 101.0 * 100.0, abs=1e-3)


def test_commission_reduces_net_return():
    bars = _bars([(99, 101, 98, 100), (100, 103, 99, 102), (102, 111, 101, 109)])
    o = _sim(bars, a=ExecutionAssumptions(slippage_bps=0.0, commission_pct=0.1))
    assert o.return_pct == pytest.approx(10.0 - 0.2)


def test_signal_close_entry_mode():
    bars = _bars([(99, 101, 98, 100), (104, 111, 103, 109)])
    o = _sim(bars, a=ExecutionAssumptions(slippage_bps=0.0, entry_mode="signal_close"))
    assert o.entry_date == SIG.isoformat()
    assert o.entry_price == 100.0
    # First forward bar opens 104 (< target) then hits target intrabar.
    assert o.exit_reason == EXIT_TARGET and o.exit_price == 110.0


def test_signal_close_mode_reads_close_from_bars_when_missing():
    bars = _bars([(99, 101, 98, 100), (100, 102, 99, 101)])
    o = simulate_trade(
        ticker="TST", signal_date=SIG, bars=bars, signal_close=None, stop_price=95.0, target_price=110.0,
        assumptions=ExecutionAssumptions(slippage_bps=0.0, entry_mode="signal_close", max_holding_days=2),
    )
    assert o.entry_price == 100.0 and o.exit_reason == EXIT_TIME


# ── missing data / levels ────────────────────────────────────────────────────


def test_missing_bars_is_no_data_not_a_trade():
    o = _sim(None)
    assert o.exit_reason == EXIT_NO_DATA
    assert o.error and "no forward bars" in o.error
    assert o.return_pct is None and o.entry_price is None


def test_bars_only_on_or_before_signal_is_no_data():
    o = _sim(_bars([(99, 101, 98, 100)]))
    assert o.exit_reason == EXIT_NO_DATA


def test_missing_columns_is_no_data():
    df = pd.DataFrame({"Close": [100.0]}, index=[pd.Timestamp(SIG + timedelta(days=1))])
    o = _sim(df)
    assert o.exit_reason == EXIT_NO_DATA and "missing columns" in (o.error or "")


def test_default_levels_when_phoenix_missing():
    bars = _bars([(99, 101, 98, 100), (100, 102, 99, 101), (101, 102, 100, 101)])
    o = _sim(bars, stop=None, target=None, a=ExecutionAssumptions(slippage_bps=0.0, max_holding_days=3))
    assert o.stop_source == "default_pct" and o.target_source == "default_pct"
    assert o.stop_price == pytest.approx(93.0)
    assert o.target_price == pytest.approx(105.0)


def test_invalid_levels_are_adjusted():
    bars = _bars([(99, 101, 98, 100), (100, 102, 99, 101)])
    o = _sim(bars, stop=105.0, target=90.0, a=ExecutionAssumptions(slippage_bps=0.0, max_holding_days=2))
    assert o.stop_source == "default_pct" and "stop_adjusted" in o.meta
    assert o.target_source == "default_pct" and "target_adjusted" in o.meta
    assert o.stop_price == pytest.approx(93.0) and o.target_price == pytest.approx(105.0)


def test_meta_round_trips_and_to_dict():
    bars = _bars([(99, 101, 98, 100), (100, 102, 99, 101)])
    o = _sim(bars, meta={"sector": "tech", "phoenix_score": 71.0})
    d = o.to_dict()
    assert d["meta"]["sector"] == "tech"
    assert set(d) >= {"ticker", "signal_date", "exit_reason", "return_pct", "r_multiple", "meta"}


# ── expectancy ───────────────────────────────────────────────────────────────


def _row(ret: float, r: float, reason: str = EXIT_TARGET, **meta) -> Dict:
    return {
        "ticker": "X",
        "signal_date": "2026-03-02",
        "entry_date": "2026-03-03",
        "exit_date": "2026-03-05",
        "exit_reason": reason,
        "return_pct": ret,
        "r_multiple": r,
        "holding_days": 2,
        "mae_pct": -1.0,
        "mfe_pct": 3.0,
        "error": None,
        "meta": meta,
    }


def test_core_stats_basic():
    rows = [_row(10, 2), _row(10, 2), _row(-5, -1, EXIT_STOP)]
    s = core_stats(rows)
    assert s["trades"] == 3 and s["wins"] == 2 and s["losses"] == 1
    assert s["win_rate_pct"] == pytest.approx(66.67, abs=0.01)
    assert s["avg_win_pct"] == 10.0 and s["avg_loss_pct"] == -5.0
    assert s["payoff_ratio"] == 2.0
    assert s["expectancy_pct"] == pytest.approx(5.0)
    assert s["expectancy_r"] == pytest.approx(1.0)
    assert s["profit_factor"] == pytest.approx(4.0)
    assert s["max_consecutive_wins"] == 2 and s["max_consecutive_losses"] == 1


def test_core_stats_empty_and_all_wins():
    assert core_stats([])["trades"] == 0
    s = core_stats([_row(5, 1), _row(5, 1)])
    assert s["losses"] == 0 and s["profit_factor"] == 999.0 and s["avg_loss_pct"] is None


def test_equity_curve_and_drawdown():
    rows = [_row(10, 2), _row(-5, -1, EXIT_STOP), _row(-5, -1, EXIT_STOP), _row(10, 2)]
    eq = equity_curve(rows, risk_per_trade_pct=10.0)
    # 100 → 120 → 108 → 97.2 → 116.64
    assert eq["end_equity"] == pytest.approx(116.64)
    assert eq["max_drawdown_pct"] == pytest.approx(19.0)
    assert len(eq["points"]) == 4


def test_verdict_labels():
    small = verdict(core_stats([_row(10, 2)] * 5))
    assert small["label"] == "insufficient_sample"
    weak = verdict(core_stats([_row(1, 0.2), _row(-5, -1, EXIT_STOP)] * 20))
    assert weak["label"] == "no_edge_at_these_assumptions"
    strong = verdict(core_stats([_row(10, 2), _row(-5, -1, EXIT_STOP)] * 20))
    assert strong["label"] == "edge_candidate" and strong["reasons"] == []


def test_score_bucket():
    assert score_bucket(None) == "n/a"
    assert score_bucket(85) != score_bucket(55)


def test_build_report_breakdowns_and_unfilled():
    rows = [
        _row(10, 2, sector="tech", phoenix_score=80, chase_risk="LOW"),
        _row(-5, -1, EXIT_STOP, sector="energy", phoenix_score=60, chase_risk="HIGH"),
        {**_row(0, 0), "exit_reason": EXIT_NO_DATA, "return_pct": None, "r_multiple": None,
         "error": "no forward bars after signal_date"},
    ]
    rep = build_expectancy_report(rows, assumptions=NO_SLIP.to_dict(), meta={"date_from": "2026-03-02"})
    assert rep["signals_total"] == 3 and rep["trades_filled"] == 2 and rep["trades_unfilled"] == 1
    assert rep["unfilled_reasons"] == {"no forward bars after signal_date": 1}
    assert set(rep["by_exit_reason"]) == {EXIT_TARGET, EXIT_STOP}
    assert set(rep["by_sector"]) == {"tech", "energy"}
    assert set(rep["by_chase_risk"]) == {"LOW", "HIGH"}
    assert rep["by_sector"]["tech"]["trades"] == 1
    assert rep["verdict"]["label"] == "insufficient_sample"
    text = format_report_text(rep)
    assert "insufficient_sample" in text and "expectancy" in text
