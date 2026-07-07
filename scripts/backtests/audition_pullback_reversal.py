"""Audition the pullback-reversal detector against completed backtest labels.

Reads master_pilot.json label sets from unified runs (target_hit already
computed with point-in-time Polygon data), re-fetches daily bars as of each
signal date, runs detect_pullback_reversal, and reports precision per tier —
including overlap with the "missed winners" (target hit while the technical
stack stayed neutral). Read-only with respect to production signals.

Usage:
  python scripts/backtests/audition_pullback_reversal.py \
      --dates 2022-09-15,2023-03-15,2025-01-15
"""

from __future__ import annotations

import argparse
import json
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, datetime
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))

from agents.polygon_data import PolygonClient  # noqa: E402
from agents.technical.pullback_reversal import detect_pullback_reversal  # noqa: E402

OUT_DIR = ROOT / "data" / "output" / "analysis"


def _load_labels(signal_date: str) -> Dict[str, Dict[str, Any]]:
    path = ROOT / "data" / "output" / "trading_runs" / f"unified_master_{signal_date}" / "master_pilot.json"
    doc = json.loads(path.read_text(encoding="utf-8"))
    rows: Dict[str, Dict[str, Any]] = {}
    for sym, row in (doc.get("tickers") or {}).items():
        if not isinstance(row, dict) or row.get("error"):
            continue
        if row.get("target_hit") is None:
            continue
        rows[str(sym).upper()] = row
    return rows


def _evaluate_date(signal_date: str, workers: int) -> Dict[str, Any]:
    labels = _load_labels(signal_date)
    as_of = date.fromisoformat(signal_date)
    client = PolygonClient()

    def _run(sym: str):
        try:
            df = client.fetch_daily_bars(sym, as_of, lookback_days=400)
        except Exception:
            return sym, None
        return sym, detect_pullback_reversal(df)

    detections: Dict[str, Dict[str, Any]] = {}
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futs = {pool.submit(_run, s): s for s in labels}
        for fut in as_completed(futs):
            sym, res = fut.result()
            if res is not None:
                detections[sym] = res

    tiers: Dict[str, Dict[str, Any]] = {}
    for tier in ("standard", "strict"):
        picked = [
            s for s, r in detections.items()
            if r["detected"] and (tier == "standard" or r["tier"] == "strict")
        ]
        tp = [s for s in picked if labels[s].get("target_hit") is True]
        fp = [s for s in picked if labels[s].get("target_hit") is False]
        # Overlap with winners the technical stack abstained on.
        missed = {
            s for s, row in labels.items()
            if row.get("target_hit") is True
            and (row.get("technical_signal") or "neutral") == "neutral"
        }
        rescued = sorted(set(tp) & missed)
        tiers[tier] = {
            "signals": len(picked),
            "TP": len(tp),
            "FP": len(fp),
            "precision_pct": round(len(tp) / len(picked) * 100.0, 1) if picked else None,
            "missed_winners_total": len(missed),
            "missed_winners_rescued": len(rescued),
            "rescued_tickers": rescued,
            "tp_tickers": sorted(tp),
            "fp_tickers": sorted(fp),
        }

    evaluated = len(labels)
    base_hits = sum(1 for r in labels.values() if r.get("target_hit") is True)
    return {
        "signal_date": signal_date,
        "evaluated": evaluated,
        "base_rate_pct": round(base_hits / evaluated * 100.0, 1) if evaluated else None,
        "tiers": tiers,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dates", required=True, help="Comma-separated signal dates with completed unified runs")
    ap.add_argument("--workers", type=int, default=12)
    args = ap.parse_args()

    results = [_evaluate_date(d.strip(), args.workers) for d in args.dates.split(",") if d.strip()]

    combined: Dict[str, Any] = {}
    for tier in ("standard", "strict"):
        sig = sum(r["tiers"][tier]["signals"] for r in results)
        tp = sum(r["tiers"][tier]["TP"] for r in results)
        fp = sum(r["tiers"][tier]["FP"] for r in results)
        rescued = sum(r["tiers"][tier]["missed_winners_rescued"] for r in results)
        missed_total = sum(r["tiers"][tier]["missed_winners_total"] for r in results)
        combined[tier] = {
            "signals": sig,
            "TP": tp,
            "FP": fp,
            "precision_pct": round(tp / sig * 100.0, 1) if sig else None,
            "missed_winners_rescued": rescued,
            "missed_winners_total": missed_total,
        }

    payload = {
        "generated_at": datetime.utcnow().isoformat() + "Z",
        "detector": "pullback_reversal v1",
        "per_date": results,
        "combined": combined,
    }
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out_path = OUT_DIR / "pullback_reversal_audition.json"
    out_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    print(json.dumps(payload, indent=2))
    print(f"\nArtifact: {out_path.relative_to(ROOT)}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
