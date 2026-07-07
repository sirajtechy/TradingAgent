"""Daily-cadence recall analysis over consecutive unified backtest runs.

Answers: if the technical pipeline runs every morning (as in production),
how much of the opportunity set does it capture over a week, versus the
single-snapshot view? Reads completed unified_master_<date> runs only.

Usage:
  python scripts/backtests/analyze_daily_cadence.py \
      --dates 2025-01-13,2025-01-14,2025-01-15,2025-01-16,2025-01-17 \
      --reference-date 2025-01-15
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent.parent.parent
OUT_DIR = ROOT / "data" / "output" / "analysis"


def _load(signal_date: str) -> Dict[str, Dict[str, Any]]:
    path = ROOT / "data" / "output" / "trading_runs" / f"unified_master_{signal_date}" / "master_pilot.json"
    doc = json.loads(path.read_text(encoding="utf-8"))
    out: Dict[str, Dict[str, Any]] = {}
    for sym, row in (doc.get("tickers") or {}).items():
        if isinstance(row, dict) and not row.get("error"):
            out[str(sym).upper()] = row
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dates", required=True)
    ap.add_argument("--reference-date", required=True, help="Snapshot whose missed winners we test for rescue")
    args = ap.parse_args()

    dates = [d.strip() for d in args.dates.split(",") if d.strip()]
    runs = {d: _load(d) for d in dates}

    per_day: List[Dict[str, Any]] = []
    flagged_days: Dict[str, List[str]] = {}
    correct_days: Dict[str, List[str]] = {}
    for d in dates:
        rows = runs[d]
        bullish = {s for s, r in rows.items() if (r.get("technical_signal") or "neutral") == "bullish"}
        tp = {s for s in bullish if rows[s].get("target_hit") is True}
        fp = {s for s in bullish if rows[s].get("target_hit") is False}
        labeled = [r for r in rows.values() if r.get("target_hit") is not None]
        hits = sum(1 for r in labeled if r.get("target_hit") is True)
        per_day.append(
            {
                "date": d,
                "signals": len(bullish),
                "TP": len(tp),
                "FP": len(fp),
                "precision_pct": round(len(tp) / len(bullish) * 100.0, 1) if bullish else None,
                "base_rate_pct": round(hits / len(labeled) * 100.0, 1) if labeled else None,
            }
        )
        for s in bullish:
            flagged_days.setdefault(s, []).append(d)
            if rows[s].get("target_hit") is True:
                correct_days.setdefault(s, []).append(d)

    union_flagged = set(flagged_days)
    union_correct = {s for s in union_flagged if s in correct_days}
    union_wrong = {
        s for s in union_flagged
        if s not in correct_days
        and any(runs[d][s].get("target_hit") is False for d in flagged_days[s] if s in runs[d])
    }

    ref = runs[args.reference_date]
    ref_missed = {
        s for s, r in ref.items()
        if r.get("target_hit") is True and (r.get("technical_signal") or "neutral") == "neutral"
    }
    rescued = sorted(s for s in ref_missed if s in union_correct)
    ref_tp = {
        s for s, r in ref.items()
        if r.get("target_hit") is True and (r.get("technical_signal") or "neutral") == "bullish"
    }

    payload = {
        "generated_at": datetime.utcnow().isoformat() + "Z",
        "dates": dates,
        "reference_date": args.reference_date,
        "per_day": per_day,
        "week_union": {
            "unique_names_flagged": len(union_flagged),
            "correct_on_at_least_one_flag_day": len(union_correct),
            "wrong_on_every_flag_day": len(union_wrong),
            "union_precision_pct": round(len(union_correct) / len(union_flagged) * 100.0, 1)
            if union_flagged
            else None,
        },
        "rescue_vs_reference_snapshot": {
            "reference_tp": len(ref_tp),
            "reference_missed_winners": len(ref_missed),
            "rescued_by_other_days": len(rescued),
            "rescued_tickers": rescued,
            "effective_week_tp": len(ref_tp | set(rescued)),
            "effective_recall_pct": round(
                len(ref_tp | set(rescued)) / (len(ref_tp) + len(ref_missed)) * 100.0, 1
            )
            if (ref_tp or ref_missed)
            else None,
            "snapshot_recall_pct": round(len(ref_tp) / (len(ref_tp) + len(ref_missed)) * 100.0, 1)
            if (ref_tp or ref_missed)
            else None,
        },
    }

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out_path = OUT_DIR / "daily_cadence_week.json"
    out_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(json.dumps(payload, indent=2))
    print(f"\nArtifact: {out_path.relative_to(ROOT)}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
