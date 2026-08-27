"""Trading Desk data builders — market health + signal track record.

Feeds the dashboard's Trading Desk home (apps/backtest-dashboard/app/desk).
Everything is advisory display data; no order placement.
"""

from __future__ import annotations

import json
from datetime import date, datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from paths import OUTPUT_DIR, ROOT  # repo-root paths module

DESK_DIR = OUTPUT_DIR / "desk"
TRADING_RUNS_DIR = OUTPUT_DIR / "trading_runs"
CONTEXT_DIR = OUTPUT_DIR / "context"
BACKTEST_LAKE_RUNS_DIR = ROOT / "data" / "backtest_lake" / "runs"


def derive_market_state(supertrend_bull: bool, above_40w_sma: bool) -> Dict[str, Any]:
    """
    IBD-style three-state exposure model from the two regime signals.

    Both bullish  -> confirmed_uptrend (full exposure)
    Mixed         -> under_pressure   (half exposure)
    Both bearish  -> correction       (cash) — matches the portfolio
                     engine's confirmed-bear liquidation condition.
    """
    if supertrend_bull and above_40w_sma:
        return {"state": "confirmed_uptrend", "exposure_pct": 100, "light": "green"}
    if not supertrend_bull and not above_40w_sma:
        return {"state": "correction", "exposure_pct": 0, "light": "red"}
    return {"state": "under_pressure", "exposure_pct": 50, "light": "yellow"}


def _regime_components(as_of: date) -> Dict[str, Any]:
    from agents.portfolio.config import load_rules
    from agents.portfolio.data_provider import PriceDataProvider
    from agents.portfolio.regime import compute_supertrend

    rules = load_rules()
    provider = PriceDataProvider()
    weekly = provider.get_weekly(rules.regime_index, as_of)
    if weekly is None or weekly.empty:
        return {"available": False}

    st = compute_supertrend(weekly, period=rules.supertrend_period, multiplier=rules.supertrend_multiplier)
    sma = weekly["Close"].rolling(rules.regime_sma_window, min_periods=10).mean()
    close = float(weekly["Close"].iloc[-1])
    sma_val = float(sma.iloc[-1]) if sma.iloc[-1] == sma.iloc[-1] else None
    supertrend_bull = bool(float(st.iloc[-1]) >= 0) if not st.empty else True
    above_sma = bool(sma_val is not None and close > sma_val)

    return {
        "available": True,
        "index": rules.regime_index,
        "close": round(close, 2),
        "sma_40w": round(sma_val, 2) if sma_val is not None else None,
        "pct_vs_sma_40w": round((close / sma_val - 1) * 100.0, 2) if sma_val else None,
        "supertrend_bull": supertrend_bull,
        "above_40w_sma": above_sma,
        **derive_market_state(supertrend_bull, above_sma),
    }


def _latest_context(as_of_date: Optional[date] = None) -> Dict[str, Any]:
    files = sorted(CONTEXT_DIR.glob("context_*.json"))
    if not files:
        return {"context_available": False, "context_stale": True}
    try:
        doc = json.loads(files[-1].read_text(encoding="utf-8"))
    except Exception:
        return {"context_available": False, "context_stale": True}
    ms = ((doc.get("agents") or {}).get("market_summary") or {}).get("native") or {}
    context_date = doc.get("as_of_date")
    age_days: Optional[int] = None
    if context_date:
        try:
            age_days = ((as_of_date or date.today()) - date.fromisoformat(str(context_date)[:10])).days
        except ValueError:
            age_days = None
    return {
        "context_available": True,
        "context_date": context_date,
        # Sector leaders/laggards only update when `mts context` runs — this can
        # lag the regime (which recomputes live) by days, hiding real rotations
        # like a fresh move into Energy until the context agents are re-run.
        "context_stale": bool(age_days is None or age_days > 1),
        "context_age_days": age_days,
        "vix": ms.get("vix"),
        "vix_regime": ms.get("vix_regime"),
        "spy_change_5d_pct": ms.get("spy_change_5d_pct"),
        "spy_change_20d_pct": ms.get("spy_change_20d_pct"),
        "sector_leaders": ms.get("sector_leaders") or [],
        "sector_laggards": ms.get("sector_laggards") or [],
        "market_signal": ms.get("signal"),
    }


def _empty_bucket() -> Dict[str, int]:
    return {"tp": 0, "fp": 0, "tn": 0, "fn": 0}


def _accumulate(bucket: Dict[str, int], predicted_positive: bool, hit: bool) -> None:
    if predicted_positive and hit:
        bucket["tp"] += 1
    elif predicted_positive and not hit:
        bucket["fp"] += 1
    elif not predicted_positive and hit:
        bucket["fn"] += 1
    else:
        bucket["tn"] += 1


def signal_track_record(runs_dir: Optional[Path] = None) -> Dict[str, Any]:
    """
    Honest full confusion matrix (TP/FP/TN/FN) recomputed from raw per-ticker
    rows across all completed unified runs — never trusts embedded
    confusion_matrix blocks (pre-2026-07-07 ones erased false positives, and
    full_enrichment-mode runs often leave by_agent empty).

    phoenix_buy / phoenix_buy_watch are derived from each row's raw
    phoenix_score against the CURRENT PhoenixSettings thresholds — not from
    the phoenix_signal string frozen into the file at generation time. A
    lake row generated under buy_threshold=70 still carries a usable score;
    re-deriving here means a later threshold change (e.g. 70->65) is
    reflected immediately, with no backtest re-run, and stays consistent
    with pipelines/lake_sweep.py's threshold sweep (same re-bucketing logic).
    Only technical_bullish still reads its frozen field — that signal isn't
    a function of the Phoenix score/threshold at all.

    Every scanned ticker with a resolved target_hit label counts, not just the
    BUY/WATCH-flagged ones, so precision AND recall are both computable —
    matches TSP's regime-aware confusion-matrix methodology.
    """
    from datetime import timedelta

    from agents.phoenix.config import PhoenixSettings

    settings = PhoenixSettings()
    runs_dir = runs_dir or TRADING_RUNS_DIR
    tiers = {
        "phoenix_buy": _empty_bucket(),
        "phoenix_buy_watch": _empty_bucket(),
        "technical_bullish": _empty_bucket(),
    }
    base = [0, 0]
    dates: List[str] = []
    skipped_immature = 0

    for mp in sorted(runs_dir.glob("unified_master_*/master_pilot.json")):
        try:
            doc = json.loads(mp.read_text(encoding="utf-8"))
        except Exception:
            continue
        manifest = doc.get("manifest") or {}
        sig_date = str(manifest.get("signal_date") or "")[:10]
        # Only fully-elapsed eval windows: an in-flight run can only report
        # hits-so-far, which understates precision.
        try:
            eval_days = int(manifest.get("eval_days") or 15)
            if date.fromisoformat(sig_date) + timedelta(days=eval_days) > date.today():
                skipped_immature += 1
                continue
        except ValueError:
            continue
        rows = [
            r for r in (doc.get("tickers") or {}).values()
            if isinstance(r, dict) and not r.get("error") and r.get("target_hit") is not None
        ]
        if not rows:
            continue
        dates.append(sig_date)
        for r in rows:
            hit = bool(r.get("target_hit"))
            base[1] += 1
            base[0] += int(hit)
            score = r.get("phoenix_score")
            is_buy = score is not None and score >= settings.buy_threshold
            is_watch_or_buy = score is not None and score >= settings.watch_threshold
            _accumulate(tiers["phoenix_buy"], is_buy, hit)
            _accumulate(tiers["phoenix_buy_watch"], is_watch_or_buy, hit)
            _accumulate(
                tiers["technical_bullish"],
                (r.get("technical_signal") or "neutral") == "bullish",
                hit,
            )

    def _fmt(bucket: Dict[str, int]) -> Dict[str, Any]:
        tp, fp, tn, fn = bucket["tp"], bucket["fp"], bucket["tn"], bucket["fn"]
        n_pos = tp + fp
        n_actual_pos = tp + fn
        precision = round(tp / n_pos * 100.0, 1) if n_pos else None
        recall = round(tp / n_actual_pos * 100.0, 1) if n_actual_pos else None
        f1 = (
            round(2 * precision * recall / (precision + recall), 1)
            if precision is not None and recall is not None and (precision + recall) > 0
            else None
        )
        specificity = round(tn / (tn + fp) * 100.0, 1) if (tn + fp) else None
        return {
            "tp": tp,
            "fp": fp,
            "tn": tn,
            "fn": fn,
            "n": n_pos,  # kept for backward compat with existing callers
            "precision_pct": precision,
            "recall_pct": recall,
            "f1_pct": f1,
            "specificity_pct": specificity,
        }

    def _fmt_base(tp_n: List[int]) -> Dict[str, Any]:
        tp, n = tp_n
        return {"tp": tp, "n": n, "precision_pct": round(tp / n * 100.0, 1) if n else None}

    return {
        "runs": len(dates),
        "run_dates": sorted(dates),
        "runs_skipped_immature": skipped_immature,
        "base_rate": _fmt_base(base),
        "tiers": {k: _fmt(v) for k, v in tiers.items()},
        "note": (
            "Full confusion matrix per tier: TP/FP/TN/FN across every scanned "
            "ticker with a resolved target, not just the flagged signals — "
            "only fully-elapsed eval windows counted."
        ),
    }


_VALID_TIERS = ("phoenix_buy", "phoenix_buy_watch", "technical_bullish")


def _tier_predicates() -> Dict[str, Any]:
    """
    Built fresh each call so phoenix_buy/phoenix_buy_watch always reflect the
    CURRENT PhoenixSettings thresholds, not whatever was true when a lake row
    was generated — same reasoning as signal_track_record() above. Only
    technical_bullish reads its frozen field; it isn't a function of the
    Phoenix score/threshold.
    """
    from agents.phoenix.config import PhoenixSettings

    settings = PhoenixSettings()
    return {
        "phoenix_buy": lambda r: r.get("phoenix_score") is not None and r["phoenix_score"] >= settings.buy_threshold,
        "phoenix_buy_watch": lambda r: r.get("phoenix_score") is not None and r["phoenix_score"] >= settings.watch_threshold,
        "technical_bullish": lambda r: (r.get("technical_signal") or "neutral") == "bullish",
    }


def build_lake_tier_breakdown(
    *,
    tier: str = "phoenix_buy",
    classification: Optional[str] = None,
    signal_date: Optional[str] = None,
    runs_dir: Optional[Path] = None,
    limit: int = 500,
) -> Dict[str, Any]:
    """
    Per-ticker rows behind one confusion-matrix tier — answers "which stocks
    are TP/FP/FN/TN here" for the aggregate numbers signal_track_record()
    reports. Same tier predicates and immature-run skip as that function, so
    counts always reconcile with the summary card.

    classification: None for all four buckets, or "tp"|"fp"|"fn"|"tn" to
    filter to one. signal_date: None scans the whole lake, or pass one date
    to scope to a single run.
    """
    from datetime import timedelta

    if tier not in _VALID_TIERS:
        return {"ok": False, "error": f"Unknown tier '{tier}'. Use one of {list(_VALID_TIERS)}."}
    if classification is not None and classification not in ("tp", "fp", "fn", "tn"):
        return {"ok": False, "error": "classification must be one of tp, fp, fn, tn"}

    runs_dir = runs_dir or BACKTEST_LAKE_RUNS_DIR
    predicate = _tier_predicates()[tier]
    rows_out: List[Dict[str, Any]] = []
    skipped_immature = 0
    dates_scanned: List[str] = []

    for mp in sorted(runs_dir.glob("unified_master_*/master_pilot.json")):
        try:
            doc = json.loads(mp.read_text(encoding="utf-8"))
        except Exception:
            continue
        manifest = doc.get("manifest") or {}
        sig_date = str(manifest.get("signal_date") or "")[:10]
        if not sig_date or (signal_date and sig_date != signal_date):
            continue
        try:
            eval_days = int(manifest.get("eval_days") or 15)
            if date.fromisoformat(sig_date) + timedelta(days=eval_days) > date.today():
                skipped_immature += 1
                continue
        except ValueError:
            continue

        dates_scanned.append(sig_date)
        for ticker, r in (doc.get("tickers") or {}).items():
            if not isinstance(r, dict) or r.get("error") or r.get("target_hit") is None:
                continue
            hit = bool(r.get("target_hit"))
            positive = bool(predicate(r))
            label = (
                "tp" if positive and hit
                else "fp" if positive and not hit
                else "fn" if not positive and hit
                else "tn"
            )
            if classification and label != classification:
                continue
            rows_out.append(
                {
                    "signal_date": sig_date,
                    "ticker": str(ticker).upper(),
                    "sector": r.get("sector"),
                    "classification": label,
                    "phoenix_signal": r.get("phoenix_signal"),
                    "phoenix_score": r.get("phoenix_score"),
                    "technical_signal": r.get("technical_signal"),
                    "pattern_name": r.get("pattern_name"),
                    "target_hit": hit,
                    "entry_price": r.get("entry_price"),
                    "exit_price": r.get("exit_price"),
                    "target_price": r.get("target_t1") or r.get("backtest_target_price"),
                    "stop_price": r.get("stop_price"),
                }
            )

    total = len(rows_out)
    rows_out.sort(key=lambda r: (r["signal_date"], r["ticker"]))
    truncated = total > limit
    return {
        "ok": True,
        "tier": tier,
        "classification": classification,
        "signal_date_filter": signal_date,
        "dates_scanned": len(dates_scanned),
        "runs_skipped_immature": skipped_immature,
        "total_rows": total,
        "truncated": truncated,
        "rows": rows_out[:limit],
    }


def build_backtest_lake_summary() -> Dict[str, Any]:
    """
    Confusion matrix + precision/recall/F1 per agent tier, computed from the
    permanent data/backtest_lake/runs/ corpus (see its README.md) — the same
    honest, full-universe recompute signal_track_record() does for the desk,
    pointed at the lake instead of the operational trading_runs/ folder.
    """
    track = signal_track_record(runs_dir=BACKTEST_LAKE_RUNS_DIR)
    lake_dates = track.get("run_dates") or []

    baseline_dir = ROOT / "data" / "backtest_lake" / "pre_refactor_2026-07-13_baseline"
    baseline_available = baseline_dir.is_dir() and any(baseline_dir.glob("unified_master_*"))

    payload = {
        "ok": True,
        "schema_version": "1.0",
        "generated_at": datetime.utcnow().isoformat() + "Z",
        "lake_dir": str(BACKTEST_LAKE_RUNS_DIR.relative_to(ROOT)),
        "date_range": {
            "first": lake_dates[0] if lake_dates else None,
            "last": lake_dates[-1] if lake_dates else None,
        },
        "pre_refactor_baseline_available": baseline_available,
        "pre_refactor_baseline_note": (
            "12 dates completed before the 2026-07-13 Phoenix refactor "
            "(Stage 2 hard gate removed, entry/risk now compute for every "
            "stage, 52w-low threshold 50%->30%) — kept separately, not "
            "representative of current Phoenix behavior."
        ) if baseline_available else None,
        **track,
    }
    out = DESK_DIR / "backtest_lake_summary.json"
    DESK_DIR.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    payload["output_path"] = str(out)
    return payload


def _find_master_pilot(signal_date: str) -> Optional[Path]:
    path = TRADING_RUNS_DIR / f"unified_master_{signal_date}" / "master_pilot.json"
    return path if path.is_file() else None


def build_candidates(
    signal_date: Optional[str] = None,
    *,
    trade_focus: bool = True,
) -> Dict[str, Any]:
    """Ranked BUY/WATCH board from the morning unified master_pilot run."""
    sig = signal_date or date.today().isoformat()
    mp = _find_master_pilot(sig)
    if mp is None:
        return {
            "ok": False,
            "signal_date": sig,
            "error": f"No master_pilot for {sig}. Run: ./bin/mts daily --date {sig}",
        }

    doc = json.loads(mp.read_text(encoding="utf-8"))
    track = signal_track_record()
    rows: List[Dict[str, Any]] = []

    for ticker, row in sorted((doc.get("tickers") or {}).items()):
        if not isinstance(row, dict) or row.get("error"):
            continue
        px_sig = str(row.get("phoenix_signal") or "").upper()
        if px_sig not in ("BUY", "WATCH"):
            continue
        score = row.get("phoenix_score")
        if trade_focus and px_sig == "WATCH" and (score is None or float(score) <= 60):
            continue

        target = row.get("target_t1") or row.get("backtest_target_price")
        rows.append(
            {
                "ticker": ticker.upper(),
                "sector": row.get("sector") or "Unknown",
                "phoenix_signal": px_sig,
                "phoenix_score": score,
                "pattern_name": row.get("pattern_name"),
                "technical_signal": row.get("technical_signal"),
                "fusion_final_signal": row.get("fusion_final_signal"),
                "fusion_orchestrator_score": row.get("fusion_orchestrator_score"),
                "entry_price": row.get("entry_price"),
                "stop_price": row.get("stop_price"),
                "target_price": target,
                "chase_risk": row.get("chase_risk"),
                "extension_summary": row.get("extension_summary"),
                "target_hit": row.get("target_hit"),
            }
        )

    rows.sort(
        key=lambda r: (
            0 if r["phoenix_signal"] == "BUY" else 1,
            -(float(r["phoenix_score"] or 0)),
            r["ticker"],
        )
    )

    buys = [r for r in rows if r["phoenix_signal"] == "BUY"]
    watches = [r for r in rows if r["phoenix_signal"] == "WATCH"]
    payload: Dict[str, Any] = {
        "ok": True,
        "schema_version": "1.0",
        "signal_date": sig,
        "generated_at": datetime.utcnow().isoformat() + "Z",
        "source": f"data/output/trading_runs/unified_master_{sig}/master_pilot.json",
        "trade_focus_only": trade_focus,
        "counts": {"buy": len(buys), "watch": len(watches), "total": len(rows)},
        "track_record": track.get("tiers", {}),
        "candidates": rows,
    }
    DESK_DIR.mkdir(parents=True, exist_ok=True)
    out = DESK_DIR / f"candidates_{sig}.json"
    out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    payload["output_path"] = str(out)
    return payload


def build_market_health(as_of: Optional[str] = None) -> Dict[str, Any]:
    as_of_date = date.fromisoformat(as_of) if as_of else date.today()
    payload = {
        "ok": True,
        "schema_version": "1.0",
        "as_of": as_of_date.isoformat(),
        "generated_at": datetime.utcnow().isoformat() + "Z",
        "regime": _regime_components(as_of_date),
        "market": _latest_context(as_of_date),
        "track_record": signal_track_record(),
    }
    DESK_DIR.mkdir(parents=True, exist_ok=True)
    out = DESK_DIR / "market_health.json"
    out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    payload["output_path"] = str(out)
    return payload


def build_desk_day(signal_date: Optional[str] = None, *, trade_focus: bool = True) -> Dict[str, Any]:
    """Write market_health.json + candidates_<date>.json for the Trading Desk home."""
    from pipelines.desk_planner import build_journal_scorecard, build_positions_board

    sig = signal_date or date.today().isoformat()
    health = build_market_health(as_of=sig)
    candidates = build_candidates(sig, trade_focus=trade_focus)
    positions = build_positions_board()
    journal = build_journal_scorecard()
    return {
        "ok": candidates.get("ok", True),
        "signal_date": sig,
        "health": health,
        "candidates": candidates,
        "positions": positions,
        "journal": journal,
    }
