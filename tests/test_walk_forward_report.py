from __future__ import annotations

from agents.portfolio.walk_forward_report import build_walk_forward_report


def _monthly(returns):
    out = []
    year, month = 2023, 1
    for r in returns:
        out.append({"month": f"{year:04d}-{month:02d}", "portfolio_value": 0.0, "return_pct": r})
        month += 1
        if month > 12:
            month = 1
            year += 1
    return out


def test_insufficient_months_returns_warning():
    report = build_walk_forward_report(_monthly([1.0, 2.0]), train_months=6, test_months=1)
    assert report["folds"] == []
    assert report["aggregate"] is None
    assert "warning" in report


def test_folds_split_and_aggregate():
    # 9 months of returns: 6mo train + 1mo test windows, stepping by test_size
    returns = [2.0, 1.0, -1.0, 3.0, 0.5, 1.5, -4.0, 2.5, 1.0]
    report = build_walk_forward_report(_monthly(returns), train_months=6, test_months=1)
    assert report["train_months"] == 6
    assert report["test_months"] == 1
    # 9 months, train=6 test=1 -> folds at i=0,1,2 (3 folds)
    assert len(report["folds"]) == 3
    assert report["folds"][0]["test_window"] == ["2023-07"]
    assert report["folds"][0]["cum_return_pct"] == -4.0
    agg = report["aggregate"]
    assert agg["fold_count"] == 3
    assert agg["profitable_folds"] == 2
    assert agg["worst_fold_return_pct"] == -4.0


def test_single_month_fold_has_no_sharpe():
    report = build_walk_forward_report(
        _monthly([1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 3.0]), train_months=6, test_months=1
    )
    assert report["folds"][0]["sharpe"] is None
    assert report["folds"][0]["months"] == 1
