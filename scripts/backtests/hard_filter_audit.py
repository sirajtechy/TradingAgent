#!/usr/bin/env python3
"""
hard_filter_audit.py — Parallel backtest for hard filter reassessment.

Runs Phoenix pipeline on N tickers × M signal dates, captures:
  - Phoenix signal, score, score breakdown
  - Hard filter pass/fail + reason
  - Pattern detected, entry setup
  - Forward 15-day evaluation: did price hit +5% target?
  - Confusion matrix classification per ticker/date

Outputs a single JSON with per-ticker-date rows and aggregate confusion matrix.
No forward data leakage: Polygon OHLCV fetched with as_of=signal_date for
signals, then a separate forward-only fetch for evaluation.

Usage:
  python3 scripts/backtests/hard_filter_audit.py
"""

import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from dotenv import load_dotenv
load_dotenv(ROOT / ".env")

TICKERS = [
    "AEYE", "AKAM", "AMBA", "CRM", "DOMO",
    "INLX", "MSTR", "NTNX", "RMBS", "SAIH",
    "SMSI", "SPT", "TEAM", "TER", "WDC",
]

SIGNAL_DATES = [
    date(2024, 4, 2),
    date(2024, 6, 4),
    date(2024, 10, 10),
    date(2024, 10, 25),
    date(2025, 7, 31),
]

EVAL_DAYS = 15
TARGET_HIT_PCT = 5.0

OUTPUT_PATH = ROOT / "data" / "output" / "hard_filter_audit.json"


def _fetch_forward_prices(ticker: str, signal_date: date, eval_days: int):
    """Fetch OHLCV for eval_days AFTER signal_date (forward evaluation only)."""
    try:
        from core.data.polygon import PolygonClient
        poly = PolygonClient()

        signal_df = poly.fetch_daily_bars(ticker, signal_date, lookback_days=5)
        if signal_df is None or signal_df.empty:
            return None
        signal_close = float(signal_df.iloc[-1]["Close"])

        end_date = signal_date + timedelta(days=eval_days + 10)
        start_date = signal_date + timedelta(days=1)
        fwd_df = poly.fetch_daily_between(ticker, start_date, end_date)
        if fwd_df is None or fwd_df.empty:
            return None

        fwd_df = fwd_df.head(eval_days)

        return {
            "signal_close": signal_close,
            "max_high": float(fwd_df["High"].max()),
            "min_low": float(fwd_df["Low"].min()),
            "final_close": float(fwd_df.iloc[-1]["Close"]),
        }
    except Exception as e:
        return {"error": str(e)}


def _run_single(ticker: str, signal_date: date) -> dict:
    """Run Phoenix pipeline for one ticker/date, then evaluate forward."""
    from agents.phoenix.graph import build_graph
    from agents.phoenix.models import PhoenixRequest
    from agents.phoenix.config import PhoenixSettings

    result = {
        "ticker": ticker,
        "signal_date": signal_date.isoformat(),
        "phoenix_signal": None,
        "score": 0,
        "score_breakdown": {},
        "hard_filter_passed": False,
        "hard_filter_reason": None,
        "pattern": None,
        "entry_type": None,
        "entry_price": None,
        "stage": None,
        "forward_eval": None,
        "target_hit": None,
        "classification": None,
        "error": None,
    }

    try:
        graph = build_graph()
        req = PhoenixRequest(ticker=ticker, as_of_date=signal_date)
        state = graph.invoke({
            "request": req,
            "settings": PhoenixSettings(),
            "account_size": 13500,
        })

        sig = state.get("phoenix_signal")
        if sig:
            result["phoenix_signal"] = sig.signal
            result["score"] = sig.score
            result["score_breakdown"] = sig.score_breakdown
            result["hard_filter_passed"] = sig.hard_filter_passed
            result["hard_filter_reason"] = sig.hard_filter_reason
            result["pattern"] = sig.pattern.pattern_name if sig.pattern else None
            result["entry_type"] = sig.entry.entry_type if sig.entry else None
            result["entry_price"] = sig.entry.entry_price if sig.entry else None
            result["stage"] = sig.stage.stage if sig.stage else None

            if sig.extension_guardrail:
                result["chase_risk"] = sig.extension_guardrail.get("chase_risk")

            if sig.warnings:
                result["warnings"] = [w for w in sig.warnings if w]

    except Exception as e:
        result["error"] = str(e)
        return result

    fwd = _fetch_forward_prices(ticker, signal_date, EVAL_DAYS)
    if fwd and "error" not in fwd:
        signal_close = fwd["signal_close"]
        if signal_close and signal_close > 0:
            max_gain_pct = ((fwd["max_high"] - signal_close) / signal_close) * 100
            final_gain_pct = ((fwd["final_close"] - signal_close) / signal_close) * 100
            hit = max_gain_pct >= TARGET_HIT_PCT

            result["forward_eval"] = {
                "signal_close": round(signal_close, 2),
                "max_high_15d": round(fwd["max_high"], 2),
                "min_low_15d": round(fwd["min_low"], 2),
                "final_close_15d": round(fwd["final_close"], 2),
                "max_gain_pct": round(max_gain_pct, 2),
                "final_gain_pct": round(final_gain_pct, 2),
            }
            result["target_hit"] = hit

            sig_val = result["phoenix_signal"]
            is_bullish = sig_val in ("BUY", "WATCH")

            if is_bullish and hit:
                result["classification"] = "TP"
            elif is_bullish and not hit:
                result["classification"] = "FP"
            elif not is_bullish and hit:
                result["classification"] = "FN"
            else:
                result["classification"] = "TN"

    return result


def main():
    print(f"Hard Filter Audit: {len(TICKERS)} tickers × {len(SIGNAL_DATES)} dates = {len(TICKERS)*len(SIGNAL_DATES)} runs")
    print(f"Tickers: {', '.join(TICKERS)}")
    print(f"Dates: {', '.join(d.isoformat() for d in SIGNAL_DATES)}")
    print(f"Eval window: {EVAL_DAYS} days, target: +{TARGET_HIT_PCT}%")
    print()

    tasks = [(t, d) for d in SIGNAL_DATES for t in TICKERS]
    results = []

    with ProcessPoolExecutor(max_workers=5) as pool:
        futures = {pool.submit(_run_single, t, d): (t, d) for t, d in tasks}
        done_count = 0
        for fut in as_completed(futures):
            t, d = futures[fut]
            done_count += 1
            try:
                r = fut.result()
                results.append(r)
                cls = r.get("classification", "?")
                sig = r.get("phoenix_signal", "?")
                sc = r.get("score", 0)
                pat = r.get("pattern", "None")
                fwd = r.get("forward_eval", {})
                gain = fwd.get("max_gain_pct", "?") if fwd else "?"
                print(f"  [{done_count}/{len(tasks)}] {t} @ {d} → {sig} (score={sc}, pat={pat}) | {cls} (max_gain={gain}%)")
            except Exception as e:
                print(f"  [{done_count}/{len(tasks)}] {t} @ {d} → ERROR: {e}")
                results.append({"ticker": t, "signal_date": d.isoformat(), "error": str(e)})

    matrix = {"TP": 0, "FP": 0, "TN": 0, "FN": 0}
    signal_counts = {"BUY": 0, "WATCH": 0, "AVOID": 0}
    filter_fails = 0
    fn_details = []
    fp_details = []

    for r in results:
        cls = r.get("classification")
        if cls:
            matrix[cls] += 1
        sig = r.get("phoenix_signal")
        if sig:
            signal_counts[sig] = signal_counts.get(sig, 0) + 1
        if not r.get("hard_filter_passed"):
            filter_fails += 1
        if cls == "FN":
            fn_details.append({
                "ticker": r["ticker"],
                "date": r["signal_date"],
                "signal": r.get("phoenix_signal"),
                "score": r.get("score"),
                "filter_passed": r.get("hard_filter_passed"),
                "filter_reason": r.get("hard_filter_reason"),
                "pattern": r.get("pattern"),
                "max_gain": r.get("forward_eval", {}).get("max_gain_pct") if r.get("forward_eval") else None,
            })
        if cls == "FP":
            fp_details.append({
                "ticker": r["ticker"],
                "date": r["signal_date"],
                "signal": r.get("phoenix_signal"),
                "score": r.get("score"),
                "pattern": r.get("pattern"),
                "max_gain": r.get("forward_eval", {}).get("max_gain_pct") if r.get("forward_eval") else None,
            })

    tp, fp, tn, fn = matrix["TP"], matrix["FP"], matrix["TN"], matrix["FN"]
    precision = tp / (tp + fp) if (tp + fp) > 0 else 0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0

    summary = {
        "config": {
            "tickers": TICKERS,
            "signal_dates": [d.isoformat() for d in SIGNAL_DATES],
            "eval_days": EVAL_DAYS,
            "target_hit_pct": TARGET_HIT_PCT,
            "total_runs": len(tasks),
        },
        "confusion_matrix": matrix,
        "metrics": {
            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "f1": round(f1, 4),
        },
        "signal_counts": signal_counts,
        "hard_filter_fails": filter_fails,
        "fn_details": sorted(fn_details, key=lambda x: -(x.get("max_gain") or 0)),
        "fp_details": sorted(fp_details, key=lambda x: (x.get("max_gain") or 0)),
        "results": sorted(results, key=lambda x: (x["signal_date"], x["ticker"])),
    }

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_PATH, "w") as f:
        json.dump(summary, f, indent=2, default=str)

    print(f"\n{'='*60}")
    print(f"HARD FILTER AUDIT RESULTS")
    print(f"{'='*60}")
    print(f"Total runs: {len(tasks)} ({len(TICKERS)} tickers × {len(SIGNAL_DATES)} dates)")
    print(f"Hard filter rejects: {filter_fails}/{len(tasks)} ({filter_fails/len(tasks)*100:.0f}%)")
    print(f"\nSignal distribution: {signal_counts}")
    print(f"\nConfusion Matrix:")
    print(f"  TP={tp}  FP={fp}")
    print(f"  FN={fn}  TN={tn}")
    print(f"\nPrecision: {precision:.1%}  Recall: {recall:.1%}  F1: {f1:.1%}")

    if fn_details:
        print(f"\nMISSED OPPORTUNITIES (FN = stock moved +{TARGET_HIT_PCT}% but signal was AVOID):")
        for d in fn_details[:10]:
            print(f"  {d['ticker']} @ {d['date']}: signal={d['signal']}, score={d['score']}, "
                  f"filter={'PASS' if d['filter_passed'] else 'FAIL'}, "
                  f"reason={d.get('filter_reason','')[:60] if d.get('filter_reason') else 'score<50'}, "
                  f"max_gain=+{d.get('max_gain',0):.1f}%")

    if fp_details:
        print(f"\nFALSE ALARMS (FP = signal was BUY/WATCH but stock didn't hit +{TARGET_HIT_PCT}%):")
        for d in fp_details[:10]:
            print(f"  {d['ticker']} @ {d['date']}: signal={d['signal']}, score={d['score']}, "
                  f"pattern={d['pattern']}, max_gain=+{d.get('max_gain',0):.1f}%")

    print(f"\nFull results: {OUTPUT_PATH}")
    return summary


if __name__ == "__main__":
    main()
