"""Centralized backtest engine — registry runs, per-agent confusion, drilldown."""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from core.persistence import get_default_store

TECHNICAL_AGENTS = [
    "technical",
    "phoenix",
    "minervini",
    "moglen",
    "breitstein",
    "mcintosh",
    "elder",
    "fusion",
]

BACKTEST_PROFILES = [
    {"id": "technical_recall", "label": "Technical recall (full stack)"},
    {"id": "phoenix_recall", "label": "Phoenix recall"},
    {"id": "enrichment_strict", "label": "Enrichment strict (precision)"},
    {"id": "phoenix_watch_bull", "label": "Phoenix WATCH + BUY"},
    {"id": "phoenix_buy_only", "label": "Phoenix BUY only"},
]

AGENT_SPECS: Dict[str, Dict[str, str]] = {
    "technical": {"signal_key": "technical_signal", "correct_key": "signal_correct_technical"},
    "phoenix": {
        "signal_key": "phoenix_signal",
        "correct_key": "signal_correct_phoenix",
        "directional_key": "phoenix_signal_directional",
    },
    "fusion": {
        "signal_key": "fusion_final_signal",
        "correct_key": "signal_correct",
        "directional_key": "fusion_signal",
    },
    "minervini": {"signal_key": "minervini_signal", "correct_key": "signal_correct_minervini"},
    "moglen": {"signal_key": "moglen_signal", "correct_key": "signal_correct_moglen"},
    "breitstein": {"signal_key": "breitstein_signal", "correct_key": "signal_correct_breitstein"},
    "mcintosh": {"signal_key": "mcintosh_signal", "correct_key": "signal_correct_mcintosh"},
    "elder": {"signal_key": "elder_signal", "correct_key": "signal_correct_elder"},
}


def _normalize_signal(raw: Any) -> str:
    s = str(raw or "").strip().lower()
    if s in ("buy", "watch"):
        return "bullish"
    if s in ("avoid", "sell"):
        return "bearish"
    return s or "neutral"


def _bucket_for_row(row: Dict[str, Any], agent_id: str) -> str:
    spec = AGENT_SPECS.get(agent_id)
    if not spec:
        return "UNLABELED"
    raw = row.get(spec.get("directional_key") or spec["signal_key"])
    sig = _normalize_signal(raw)
    correct = row.get(spec["correct_key"])
    if correct is None and isinstance(row.get("evaluation"), dict):
        correct = row["evaluation"].get(spec["correct_key"])
    if correct is None:
        return "UNLABELED" if sig in ("bullish", "bearish") else "NEUTRAL"
    ok = bool(correct)
    if sig == "bullish":
        return "TP" if ok else "FP"
    if sig == "bearish":
        return "TN" if ok else "FN"
    return "NEUTRAL"


def list_runs(
    *,
    limit: int = 50,
    signal_date: Optional[str] = None,
    sector: Optional[str] = None,
    profile: Optional[str] = None,
) -> Dict[str, Any]:
    store = get_default_store()
    runs = store.list_runs(limit=min(500, max(limit, 1) * 3))
    out: List[Dict[str, Any]] = []
    for r in runs:
        if signal_date and r.get("signal_date") != signal_date:
            continue
        if sector and (r.get("sector") or "") != sector:
            continue
        if profile and (r.get("backtest_signal_profile") or "") != profile:
            continue
        tp = int(r.get("technical_tp") or 0)
        fp = int(r.get("technical_fp") or 0)
        fn = int(r.get("technical_fn") or 0)
        labeled = tp + fp + fn + int((r.get("meta") or {}).get("tn") or 0)
        precision = round(100 * tp / (tp + fp), 1) if (tp + fp) > 0 else None
        out.append({**r, "technical_precision_pct": precision, "has_labels": labeled > 0})
        if len(out) >= limit:
            break
    sectors = sorted({str(r.get("sector") or "") for r in store.list_runs(limit=500) if r.get("sector")})
    dates = sorted({str(r.get("signal_date") or "") for r in store.list_runs(limit=500) if r.get("signal_date")}, reverse=True)
    return {"ok": True, "runs": out, "sectors": sectors, "signal_dates": dates[:30], "profiles": BACKTEST_PROFILES}


def get_run(run_key: str) -> Dict[str, Any]:
    store = get_default_store()
    run = store.get_run(run_key)
    if not run:
        return {"ok": False, "error": f"Run not found: {run_key}"}
    by_agent = (run.get("confusion_matrix") or {}).get("cumulative", {}).get("by_agent") or {}
    agents = [a for a in TECHNICAL_AGENTS if a in by_agent]
    if not agents:
        agents = sorted(by_agent.keys())
    return {"ok": True, "run": run, "agents": agents}


def drilldown(
    run_key: str,
    *,
    agent: str = "phoenix",
    bucket: str = "FP",
    limit: int = 200,
) -> Dict[str, Any]:
    store = get_default_store()
    run = store.get_run(run_key)
    if not run:
        return {"ok": False, "error": f"Run not found: {run_key}"}
    tickers = run.get("tickers") or {}
    bucket = bucket.upper()
    rows: List[Dict[str, Any]] = []
    for sym, row in tickers.items():
        if not isinstance(row, dict):
            continue
        if _bucket_for_row(row, agent) != bucket:
            continue
        spec = AGENT_SPECS.get(agent, {})
        rows.append(
            {
                "ticker": str(sym).upper(),
                "sector": row.get("sector"),
                "signal": _normalize_signal(row.get(spec.get("directional_key") or spec.get("signal_key", ""))),
                "phoenix_signal": row.get("phoenix_signal"),
                "phoenix_score": row.get("phoenix_score"),
                "target_hit": row.get("target_hit"),
                "entry_price": row.get("entry_price"),
                "stop_price": row.get("stop_price"),
                "target_t1": row.get("target_t1"),
                "target_t2": row.get("target_t2"),
                "backtest_target_price": row.get("backtest_target_price"),
                "target_hit_date": row.get("target_hit_date"),
                "exit_price": row.get("exit_price"),
            }
        )
    rows.sort(key=lambda x: str(x["ticker"]))
    by_agent = (run.get("confusion_matrix") or {}).get("cumulative", {}).get("by_agent") or {}
    met = by_agent.get(agent) or {}
    count = int(met.get(bucket) or 0)
    return {
        "ok": True,
        "run_key": run_key,
        "agent": agent,
        "bucket": bucket,
        "count": count,
        "returned": len(rows[:limit]),
        "tickers": rows[:limit],
        "signal_date": run.get("signal_date"),
    }


def compare_runs(run_keys: List[str]) -> Dict[str, Any]:
    store = get_default_store()
    comparisons: List[Dict[str, Any]] = []
    for rk in run_keys[:5]:
        run = store.get_run(rk)
        if not run:
            continue
        by_agent = (run.get("confusion_matrix") or {}).get("cumulative", {}).get("by_agent") or {}
        phoenix = by_agent.get("phoenix") or by_agent.get("technical") or {}
        tp, fp = int(phoenix.get("TP") or 0), int(phoenix.get("FP") or 0)
        comparisons.append(
            {
                "run_key": rk,
                "signal_date": run.get("signal_date"),
                "profile": run.get("backtest_signal_profile"),
                "sector": run.get("sector"),
                "ticker_count": run.get("ticker_count"),
                "phoenix": phoenix,
                "precision_pct": round(100 * tp / (tp + fp), 1) if (tp + fp) else None,
            }
        )
    return {"ok": True, "comparisons": comparisons}


def labeling_status(signal_date: str) -> Dict[str, Any]:
    from services.confusion_lab import load_master_pilot

    doc = load_master_pilot(signal_date)
    if not doc:
        return {"ok": False, "signal_date": signal_date, "has_pilot": False, "labeled_count": 0}
    tickers = doc.get("tickers") or {}
    total = len(tickers)
    labeled = sum(1 for r in tickers.values() if isinstance(r, dict) and r.get("target_hit") is not None)
    eval_days = int((doc.get("manifest") or {}).get("eval_days") or 15)
    return {
        "ok": True,
        "signal_date": signal_date,
        "has_pilot": True,
        "total_tickers": total,
        "labeled_count": labeled,
        "label_pct": round(100 * labeled / total, 1) if total else 0,
        "eval_days": eval_days,
        "labels_ready": labeled > 0 and labeled >= total * 0.5,
        "guidance": (
            "Labels mature after eval window elapses. Use Backtest Lab with a labeled date for precision metrics."
            if labeled < total * 0.5
            else "Sufficient labels for precision-focused analysis."
        ),
    }
