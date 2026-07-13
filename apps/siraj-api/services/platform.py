"""Universe, signals, today, desk, chief service wrappers."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from typing import Any, Dict, List, Optional

from config import RESEARCH_DIR, ROOT, UNIVERSE_PATH


def load_universe() -> Dict[str, Any]:
    if not UNIVERSE_PATH.is_file():
        return {"ok": False, "error": "Universe file missing", "sectors": {}, "total": 0}
    doc = json.loads(UNIVERSE_PATH.read_text(encoding="utf-8"))
    sectors: Dict[str, List[str]] = {}
    if isinstance(doc, dict):
        for k, v in doc.items():
            if isinstance(v, list):
                sectors[k] = [str(t).upper() for t in v]
            elif isinstance(v, dict) and "tickers" in v:
                sectors[k] = [str(t).upper() for t in v["tickers"]]
    total = sum(len(v) for v in sectors.values())
    return {"ok": True, "sectors": sectors, "total": total, "source": str(UNIVERSE_PATH.relative_to(ROOT))}


def get_today_bundle(signal_date: Optional[str] = None) -> Dict[str, Any]:
    sig = signal_date or date.today().isoformat()
    from pipelines.desk import build_candidates, build_market_health, signal_track_record
    from services.confusion_lab import full_confusion_report, master_pilot_path

    health = build_market_health(as_of=sig)
    candidates = build_candidates(sig)
    track = signal_track_record()
    confusion = full_confusion_report(sig)
    mp = master_pilot_path(sig)
    labeling = None
    from services.backtest_engine import labeling_status

    labeling = labeling_status(sig)
    slices = confusion.get("precision_slices") or {}
    slice75 = slices.get("phoenix_buy_75") or {}
    matrix75 = slice75.get("matrix") or {}
    focus75 = slice75.get("precision_focus") or {}
    labels_ready = bool(labeling.get("labels_ready"))
    return {
        "ok": True,
        "signal_date": sig,
        "master_pilot": str(mp.relative_to(ROOT)) if mp else None,
        "health": health,
        "candidates": candidates,
        "track_record": track,
        "labeling": labeling,
        "confusion_summary": {
            "ok": confusion.get("ok", False) and labels_ready,
            "labels_ready": labels_ready,
            "labeled_count": labeling.get("labeled_count"),
            "total_tickers": labeling.get("total_tickers"),
            "phoenix_buy_precision": matrix75.get("precision_pct") if labels_ready else None,
            "fn_count": focus75.get("fn_count") if labels_ready else None,
            "fp_count": focus75.get("fp_count") if labels_ready else None,
            "guidance": labeling.get("guidance"),
        },
    }


def get_chief_brief(signal_date: Optional[str] = None) -> Dict[str, Any]:
    sig = signal_date or date.today().isoformat()
    path = RESEARCH_DIR / sig / "chief_summary.json"
    scan_path = RESEARCH_DIR / sig / "buy_brief_scan.json"
    out: Dict[str, Any] = {"ok": False, "signal_date": sig}
    if path.is_file():
        out["chief"] = json.loads(path.read_text(encoding="utf-8"))
        out["ok"] = True
    if scan_path.is_file():
        out["scan"] = json.loads(scan_path.read_text(encoding="utf-8"))
    if not out.get("ok"):
        out["error"] = f"No chief summary for {sig}. Run daily ops first."
    return out


def get_desk_bundle(signal_date: Optional[str] = None) -> Dict[str, Any]:
    from pipelines.desk import build_desk_day

    sig = signal_date or date.today().isoformat()
    return build_desk_day(sig)


def get_analyze(ticker: str, signal_date: Optional[str] = None, fusion: str = "full") -> Dict[str, Any]:
    sig = signal_date or date.today().isoformat()
    path = RESEARCH_DIR / sig / f"{ticker.upper()}_analyze.json"
    if path.is_file():
        return {"ok": True, "ticker": ticker.upper(), "date": sig, "data": json.loads(path.read_text(encoding="utf-8"))}
    return {"ok": False, "error": f"No analyze cache for {ticker} on {sig}. Run analyze with fusion={fusion}."}
