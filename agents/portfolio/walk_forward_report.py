"""Walk-forward out-of-sample reporting for a portfolio backtest.

The portfolio engine is rule-based (no fitted parameters), so this does not
retrain anything between folds. It splits the backtest's monthly equity
curve into rolling test windows (via core.evaluation.walk_forward) and
reports per-fold + aggregate metrics, so one blended CAGR/Sharpe number
can't hide a run that was carried by a single lucky stretch.
"""

from __future__ import annotations

import math
from datetime import date
from typing import Any, Dict, List, Tuple

from core.evaluation.walk_forward import split_walk_forward_windows


def _parse_month(key: str) -> date:
    y, m = key.split("-")
    return date(int(y), int(m), 1)


def _fold_metrics(fold_returns: List[float]) -> Dict[str, Any]:
    if not fold_returns:
        return {
            "months": 0,
            "cum_return_pct": None,
            "max_drawdown_pct": None,
            "sharpe": None,
            "worst_month_pct": None,
            "best_month_pct": None,
        }
    cum = 1.0
    peak = 1.0
    max_dd = 0.0
    for r in fold_returns:
        cum *= 1 + r / 100.0
        peak = max(peak, cum)
        if peak > 0:
            max_dd = max(max_dd, (peak - cum) / peak * 100.0)
    mean = sum(fold_returns) / len(fold_returns)
    sharpe = None
    if len(fold_returns) > 1:
        var = sum((r - mean) ** 2 for r in fold_returns) / (len(fold_returns) - 1)
        std = math.sqrt(var) if var > 0 else 0.0
        if std > 0:
            sharpe = round((mean / std) * math.sqrt(12), 2)
    return {
        "months": len(fold_returns),
        "cum_return_pct": round((cum - 1.0) * 100.0, 2),
        "max_drawdown_pct": round(max_dd, 2),
        "sharpe": sharpe,
        "worst_month_pct": round(min(fold_returns), 2),
        "best_month_pct": round(max(fold_returns), 2),
    }


def build_walk_forward_report(
    monthly_returns: List[Dict[str, Any]],
    *,
    train_months: int = 6,
    test_months: int = 1,
) -> Dict[str, Any]:
    """
    monthly_returns: output of agents.portfolio.metrics.monthly_returns_from_curve.
    """
    dated: List[Tuple[date, str, float]] = [
        (_parse_month(m["month"]), m["month"], m["return_pct"])
        for m in monthly_returns
        if m.get("return_pct") is not None
    ]
    if len(dated) < train_months + test_months:
        return {
            "train_months": train_months,
            "test_months": test_months,
            "folds": [],
            "aggregate": None,
            "warning": (
                f"Only {len(dated)} scored months available — need at least "
                f"{train_months + test_months} for a {train_months}mo train / "
                f"{test_months}mo test walk-forward split."
            ),
        }

    month_pairs = [(d, d) for d, _, _ in dated]
    splits = split_walk_forward_windows(month_pairs, train_size=train_months, test_size=test_months)

    return_by_date = {d: r for d, _, r in dated}
    label_by_date = {d: label for d, label, _ in dated}

    folds: List[Dict[str, Any]] = []
    for _train, test in splits:
        test_dates = [d for d, _ in test]
        test_returns = [return_by_date[d] for d in test_dates if d in return_by_date]
        folds.append(
            {
                "test_window": [label_by_date[d] for d in test_dates],
                **_fold_metrics(test_returns),
            }
        )

    fold_cum_returns = [f["cum_return_pct"] for f in folds if f.get("cum_return_pct") is not None]
    fold_dds = [f["max_drawdown_pct"] for f in folds if f.get("max_drawdown_pct") is not None]
    profitable_folds = sum(1 for r in fold_cum_returns if r > 0)
    mean_fold_return = sum(fold_cum_returns) / len(fold_cum_returns) if fold_cum_returns else None

    std_fold_return = None
    if mean_fold_return is not None and len(fold_cum_returns) > 1:
        var = sum((r - mean_fold_return) ** 2 for r in fold_cum_returns) / (len(fold_cum_returns) - 1)
        std_fold_return = round(math.sqrt(var), 2) if var > 0 else 0.0

    aggregate = {
        "fold_count": len(folds),
        "profitable_folds": profitable_folds,
        "profitable_fold_pct": round(profitable_folds / len(folds) * 100.0, 1) if folds else None,
        "mean_fold_return_pct": round(mean_fold_return, 2) if mean_fold_return is not None else None,
        "std_fold_return_pct": std_fold_return,
        "worst_fold_return_pct": round(min(fold_cum_returns), 2) if fold_cum_returns else None,
        "worst_fold_drawdown_pct": round(max(fold_dds), 2) if fold_dds else None,
    }

    return {
        "train_months": train_months,
        "test_months": test_months,
        "folds": folds,
        "aggregate": aggregate,
    }
