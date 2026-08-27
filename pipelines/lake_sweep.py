"""Threshold sweep + expectancy analysis over the backtest lake.

The lake stores every scanned ticker's raw ``phoenix_score`` alongside its
realized outcome (``target_hit``, entry/exit/stop/target prices). That means
score-threshold changes can be evaluated by RE-BUCKETING existing rows —
no backtest re-runs needed. This module produces, for each candidate BUY
cutoff:

  - the full confusion matrix (TP/FP/TN/FN) and precision/recall/F1
  - expectancy per signal, the number that actually drives P&L:
        expectancy = win% x avg_win - loss% x avg_loss
    where a win realizes (target_t1 - entry)/entry and a loss realizes the
    end-of-window exit return floored at the stop distance (i.e. we assume
    the stop is respected — losses can't exceed it). Stop fallback is -7.5%
    when a row has no stop price.

Anti-overfitting protocol: results are split into a 2024 calibration set and
a 2025 validation set. Pick the operating threshold on 2024, accept it only
if it holds on 2025 — never tune on the year you report.
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from paths import ROOT

BACKTEST_LAKE_RUNS_DIR = ROOT / "data" / "backtest_lake" / "runs"
DEFAULT_THRESHOLDS = list(range(40, 90, 5))
DEFAULT_STOP_PCT = 0.075  # matches the desk's 7.5% fallback stop assumption


def _load_lake_rows(runs_dir: Optional[Path] = None) -> List[Dict[str, Any]]:
    """Flat list of resolved per-ticker rows across every lake run."""
    runs_dir = runs_dir or BACKTEST_LAKE_RUNS_DIR
    rows: List[Dict[str, Any]] = []
    for mp in sorted(runs_dir.glob("unified_master_*/master_pilot.json")):
        try:
            doc = json.loads(mp.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        sig_date = str((doc.get("manifest") or {}).get("signal_date") or "")[:10]
        if not sig_date:
            continue
        for ticker, r in (doc.get("tickers") or {}).items():
            if not isinstance(r, dict) or r.get("error"):
                continue
            if r.get("target_hit") is None or r.get("phoenix_score") is None:
                continue
            rows.append(
                {
                    "signal_date": sig_date,
                    "ticker": str(ticker).upper(),
                    "score": float(r["phoenix_score"]),
                    "hit": bool(r["target_hit"]),
                    "entry": r.get("entry_price"),
                    "exit": r.get("exit_price"),
                    "stop": r.get("stop_price"),
                    "target": r.get("target_t1") or r.get("backtest_target_price"),
                }
            )
    return rows


def _realized_return(row: Dict[str, Any]) -> Optional[float]:
    """
    Fractional per-signal return under the trade model documented above.
    None when the row lacks the prices needed to compute it.
    """
    entry = row.get("entry")
    if not entry or float(entry) <= 0:
        return None
    entry = float(entry)

    if row["hit"]:
        target = row.get("target")
        if target and float(target) > 0:
            return (float(target) - entry) / entry
        return None

    stop = row.get("stop")
    stop_frac = (entry - float(stop)) / entry if stop and float(stop) > 0 else DEFAULT_STOP_PCT
    exit_p = row.get("exit")
    if exit_p and float(exit_p) > 0:
        raw = (float(exit_p) - entry) / entry
        return max(raw, -abs(stop_frac))
    return -abs(stop_frac)


def _metrics_at_threshold(rows: List[Dict[str, Any]], threshold: float) -> Dict[str, Any]:
    tp = fp = tn = fn = 0
    returns: List[float] = []
    for r in rows:
        positive = r["score"] >= threshold
        if positive and r["hit"]:
            tp += 1
        elif positive:
            fp += 1
        elif r["hit"]:
            fn += 1
        else:
            tn += 1
        if positive:
            ret = _realized_return(r)
            if ret is not None:
                returns.append(ret)

    n_pos = tp + fp
    n_actual = tp + fn
    precision = round(tp / n_pos * 100.0, 1) if n_pos else None
    recall = round(tp / n_actual * 100.0, 1) if n_actual else None
    f1 = (
        round(2 * precision * recall / (precision + recall), 1)
        if precision and recall and (precision + recall) > 0
        else None
    )

    wins = [x for x in returns if x > 0]
    losses = [x for x in returns if x <= 0]
    expectancy = round(sum(returns) / len(returns) * 100.0, 2) if returns else None

    return {
        "threshold": threshold,
        "tp": tp,
        "fp": fp,
        "tn": tn,
        "fn": fn,
        "signals": n_pos,
        "precision_pct": precision,
        "recall_pct": recall,
        "f1_pct": f1,
        "expectancy_pct_per_signal": expectancy,
        "avg_win_pct": round(sum(wins) / len(wins) * 100.0, 2) if wins else None,
        "avg_loss_pct": round(sum(losses) / len(losses) * 100.0, 2) if losses else None,
        "win_count": len(wins),
        "loss_count": len(losses),
    }


def sweep_lake_thresholds(
    runs_dir: Optional[Path] = None,
    thresholds: Optional[List[int]] = None,
) -> Dict[str, Any]:
    """Full sweep: combined + 2024-calibration + 2025-validation splits."""
    thresholds = thresholds or DEFAULT_THRESHOLDS
    rows = _load_lake_rows(runs_dir)

    splits = {
        "combined": rows,
        "calibration_2024": [r for r in rows if r["signal_date"].startswith("2024")],
        "validation_2025": [r for r in rows if r["signal_date"].startswith("2025")],
    }

    payload: Dict[str, Any] = {
        "ok": True,
        "schema_version": "1.0",
        "generated_at": datetime.utcnow().isoformat() + "Z",
        "rows_total": len(rows),
        "run_dates": sorted({r["signal_date"] for r in rows}),
        "trade_model": (
            "win = (target_t1 - entry)/entry on target_hit; "
            "loss = end-of-window exit return floored at stop distance "
            f"(fallback stop {DEFAULT_STOP_PCT * 100:.1f}%). Stops assumed respected."
        ),
        "protocol": "Choose threshold on calibration_2024; accept only if it holds on validation_2025.",
        "splits": {},
    }
    for name, split_rows in splits.items():
        base_hits = sum(1 for r in split_rows if r["hit"])
        payload["splits"][name] = {
            "rows": len(split_rows),
            "base_rate_pct": round(base_hits / len(split_rows) * 100.0, 1) if split_rows else None,
            "by_threshold": [_metrics_at_threshold(split_rows, t) for t in thresholds],
        }
    return payload


def write_sweep(runs_dir: Optional[Path] = None) -> Dict[str, Any]:
    from pipelines.desk import DESK_DIR

    payload = sweep_lake_thresholds(runs_dir)
    DESK_DIR.mkdir(parents=True, exist_ok=True)
    out = DESK_DIR / "lake_threshold_sweep.json"
    out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    payload["output_path"] = str(out)
    return payload
