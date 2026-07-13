"""Confusion matrix lab — precision-first analytics on master_pilot rows."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from config import TRADING_RUNS
from core.evaluation.confusion import build_confusion_payload
from core.evaluation.technical_confusion import build_technical_confusion_payload, diagnose_technical_rows
from core.universe import empty_matrix, matrix_metrics, update_matrix


def master_pilot_path(signal_date: str) -> Optional[Path]:
    p = TRADING_RUNS / f"unified_master_{signal_date}" / "master_pilot.json"
    return p if p.is_file() else None


def latest_labeled_date() -> Optional[str]:
    best: Optional[str] = None
    best_n = 0
    for mp in sorted(TRADING_RUNS.glob("unified_master_*/master_pilot.json")):
        try:
            doc = json.loads(mp.read_text(encoding="utf-8"))
        except Exception:
            continue
        n = sum(
            1
            for r in (doc.get("tickers") or {}).values()
            if isinstance(r, dict) and r.get("target_hit") is not None
        )
        if n > best_n:
            best_n = n
            best = str((doc.get("manifest") or {}).get("signal_date") or mp.parent.name.replace("unified_master_", ""))[:10]
    return best if best_n > 0 else None


def load_master_pilot(signal_date: str) -> Optional[Dict[str, Any]]:
    path = master_pilot_path(signal_date)
    if not path:
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def _rows_from_master(doc: Dict[str, Any]) -> List[Dict[str, Any]]:
    out: List[Dict[str, Any]] = []
    for ticker, row in (doc.get("tickers") or {}).items():
        if not isinstance(row, dict):
            continue
        r = dict(row)
        r["ticker"] = str(ticker).upper()
        out.append(r)
    return out


def phoenix_slice_matrix(
    rows: List[Dict[str, Any]],
    *,
    min_score: float = 70.0,
    signals: tuple = ("BUY",),
    use_target_hit: bool = True,
) -> Dict[str, Any]:
    """
    Precision-focused Phoenix slice: predicted = BUY (optionally score-filtered).
    Actual positive = target_hit True (TP accuracy focus).
    """
    m = empty_matrix()
    trade_rows: List[Dict[str, Any]] = []
    for row in rows:
        if row.get("error"):
            continue
        px = str(row.get("phoenix_signal") or "").upper()
        score = float(row.get("phoenix_score") or 0)
        hit = row.get("target_hit")
        if hit is None and not use_target_hit:
            continue
        predicted = px in signals and score >= min_score
        if use_target_hit:
            if hit is None:
                continue
            actual_up = bool(hit)
        else:
            actual_up = row.get("signal_correct_phoenix") is True or (
                str(row.get("technical_signal") or "").lower() == "bullish" and row.get("signal_correct_technical") is True
            )
        trade_rows.append(
            {
                "ticker": row.get("ticker"),
                "sector": row.get("sector"),
                "phoenix_signal": px,
                "phoenix_score": score,
                "target_hit": hit,
                "predicted_bullish": predicted,
                "actual_up": actual_up,
                "classification": (
                    "TP" if predicted and actual_up
                    else "FP" if predicted and not actual_up
                    else "FN" if not predicted and actual_up
                    else "TN"
                ),
            }
        )
        if predicted:
            update_matrix(m, {"signal": "bullish", "signal_correct": actual_up})
        else:
            if actual_up:
                m["FN"] += 1
            else:
                m["TN"] += 1
    met = matrix_metrics(m)
    met["min_score"] = min_score
    met["signals"] = list(signals)
    fp_tickers = [t for t in trade_rows if t["classification"] == "FP"]
    fn_tickers = [t for t in trade_rows if t["classification"] == "FN"]
    tp_tickers = [t for t in trade_rows if t["classification"] == "TP"]
    return {
        "matrix": met,
        "counts": {"TP": met["TP"], "FP": met["FP"], "TN": met["TN"], "FN": met["FN"]},
        "precision_focus": {
            "fp_tickers": fp_tickers[:50],
            "fn_tickers": fn_tickers[:50],
            "tp_tickers": tp_tickers[:50],
            "fp_count": len(fp_tickers),
            "fn_count": len(fn_tickers),
            "guidance": "Raise min_score to cut FP. Lower min_score or include WATCH to capture FN opportunities.",
        },
        "trade_rows": trade_rows,
    }


def full_confusion_report(signal_date: str) -> Dict[str, Any]:
    doc = load_master_pilot(signal_date)
    if not doc:
        return {"ok": False, "error": f"No master_pilot for {signal_date}"}
    rows = _rows_from_master(doc)
    technical = build_technical_confusion_payload(rows, meta={"signal_date": signal_date})
    full = build_confusion_payload(rows, meta={"signal_date": signal_date})
    diagnostics = diagnose_technical_rows(rows)
    slices = {
        "phoenix_buy_70": phoenix_slice_matrix(rows, min_score=70, signals=("BUY",)),
        "phoenix_buy_75": phoenix_slice_matrix(rows, min_score=75, signals=("BUY",)),
        "phoenix_buy_80": phoenix_slice_matrix(rows, min_score=80, signals=("BUY",)),
        "phoenix_buy_watch_70": phoenix_slice_matrix(rows, min_score=70, signals=("BUY", "WATCH")),
    }
    return {
        "ok": True,
        "signal_date": signal_date,
        "manifest": doc.get("manifest") or {},
        "technical_confusion": technical,
        "full_confusion": full,
        "diagnostics": diagnostics,
        "precision_slices": slices,
        "embedded_matrix": doc.get("confusion_matrix"),
    }


def slice_with_thresholds(
    signal_date: str,
    *,
    min_score: float = 75.0,
    include_watch: bool = False,
) -> Dict[str, Any]:
    doc = load_master_pilot(signal_date)
    if not doc:
        return {"ok": False, "error": f"No master_pilot for {signal_date}"}
    rows = _rows_from_master(doc)
    sigs = ("BUY", "WATCH") if include_watch else ("BUY",)
    result = phoenix_slice_matrix(rows, min_score=min_score, signals=sigs)
    return {"ok": True, "signal_date": signal_date, **result}
