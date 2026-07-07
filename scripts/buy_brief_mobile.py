#!/usr/bin/env python3
"""OpenClaw/mobile JSON API — ranked BUY brief from master_pilot + optional fusion deep-dive."""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _default_signal_date() -> str:
    """Pre-market daily uses today's session date (matches ``./bin/mts daily``)."""
    return date.today().isoformat()


def _brief_path(signal_date: str) -> Path:
    return ROOT / "data" / "output" / "research" / signal_date / "buy_brief.json"


def _scan_path(signal_date: str) -> Path:
    return ROOT / "data" / "output" / "research" / signal_date / "buy_brief_scan.json"


def _fusion_summary(doc: Dict[str, Any]) -> Dict[str, Any]:
    fus = doc.get("fusion") or {}
    px = doc.get("phoenix") or {}
    fund = doc.get("fundamental") or {}
    px_sig = px.get("phoenix_signal") or px.get("signal")
    return {
        "final_signal": fus.get("final_signal"),
        "orchestrator_score": fus.get("orchestrator_score"),
        "advisory_verdict": fus.get("advisory_verdict"),
        "conflict_detected": fus.get("conflict_detected"),
        "phoenix_signal": px_sig,
        "phoenix_score": px.get("score") or px.get("phoenix_score"),
        "fundamental_signal": fund.get("signal") or fund.get("experimental_signal"),
        "fundamental_score": fund.get("score") or fund.get("experimental_score"),
    }


def _rank_key(item: Dict[str, Any]) -> tuple:
    px = str(item.get("phoenix_signal") or "").upper()
    buy_rank = 0 if px == "BUY" else (1 if px == "WATCH" else 2)
    score = item.get("orchestrator_score")
    if score is None:
        score = item.get("phoenix_score")
    try:
        score_f = float(score) if score is not None else -1.0
    except (TypeError, ValueError):
        score_f = -1.0
    conflict = 1 if item.get("conflict_detected") else 0
    return (buy_rank, conflict, -score_f, item.get("ticker") or "")


def cmd_scan(
    *,
    signal_date: Optional[str] = None,
    trade_focus: bool = True,
    write: bool = False,
) -> Dict[str, Any]:
    from pipelines.watchlist import load_watchlist_from_master

    sig = signal_date or _default_signal_date()
    rows, meta = load_watchlist_from_master(
        signal_date=sig,
        signals=("BUY", "WATCH"),
        trade_focus_only=trade_focus,
    )
    if meta.get("error") and not rows:
        return {
            "ok": False,
            "command": "scan",
            "signal_date": sig,
            "error": meta["error"],
            "hint": "Run: python3 scripts/ops_loop_mobile.py run  OR  ./bin/mts daily --date DATE",
        }

    candidates: List[Dict[str, Any]] = []
    for row in rows:
        candidates.append(
            {
                "ticker": row.ticker,
                "sector": row.sector,
                "phoenix_signal": row.phoenix_signal,
                "phoenix_score": row.phoenix_score,
                "fusion_final_signal": row.fusion_final_signal,
                "fusion_orchestrator_score": row.fusion_orchestrator_score,
            }
        )

    eligible_path = ROOT / "data" / "output" / "trading_runs" / f"unified_master_{meta.get('signal_date', sig)}"
    eligible_json = eligible_path / "eligible_stocks_export.json"
    eligible_count = None
    if eligible_json.is_file():
        try:
            elig = json.loads(eligible_json.read_text(encoding="utf-8"))
            eligible_count = len(elig.get("eligible_tickers") or [])
        except (OSError, json.JSONDecodeError):
            pass

    payload = {
        "ok": True,
        "command": "scan",
        "signal_date": meta.get("signal_date", sig),
        "source": meta.get("source_path"),
        "trade_focus_only": trade_focus,
        "counts": {
            "buy": meta.get("buy_count", 0),
            "watch": meta.get("watch_count", 0),
            "total": meta.get("total", len(candidates)),
            "eligible_export": eligible_count,
        },
        "candidates": candidates,
        "top_buys": [c for c in candidates if c.get("phoenix_signal") == "BUY"][:20],
    }
    if write:
        out = _scan_path(str(payload["signal_date"]))
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        payload["scan_path"] = str(out.relative_to(ROOT))
    return payload


def _chief_summary_path(signal_date: str) -> Path:
    return ROOT / "data" / "output" / "research" / signal_date / "chief_summary.json"


def _chief_markdown_path(signal_date: str) -> Path:
    return ROOT / "data" / "output" / "research" / signal_date / "chief_brief_mobile.md"


def _watchlist_analyze_path(signal_date: str) -> Path:
    return ROOT / "data" / "output" / "research" / signal_date / "watchlist_analyze.json"


def _chief_action(verdict: Optional[str], chase_risk: Optional[str]) -> str:
    v = (verdict or "").upper()
    chase = (chase_risk or "").lower()
    if v == "AVOID":
        return "Do not buy — strategy / gate conflict"
    if v == "HOLD":
        return "Hold — avoid new longs"
    if v in ("STRONG BUY", "BUY", "BULLISH"):
        if chase in ("elevated", "high", "severe"):
            return "Buy on pullback only — extended"
        if chase == "moderate":
            return "Disciplined entry with stop — moderate extension"
        return "Actionable buy — confirm at open"
    return "Review — mixed signals"


def _pick_from_analyze(doc: Dict[str, Any]) -> Dict[str, Any]:
    fus = doc.get("fusion") or {}
    px = doc.get("phoenix") or {}
    ext = px.get("extension_guardrail") or {}
    if not ext and isinstance(px.get("report"), dict):
        ext = px["report"].get("extension_guardrail") or {}
    metrics = ext.get("metrics") or {}
    pat = px.get("pattern") or {}
    stage = px.get("stage") or {}
    fund = doc.get("fundamental") or {}
    fs = fund.get("experimental_score") or fund.get("score")
    if isinstance(fs, dict):
        fund_score = fs.get("score")
        fund_band = fs.get("band")
    else:
        fund_score = fs
        fund_band = fund.get("band")
    tech = doc.get("technical") or {}
    insider = doc.get("insider") or {}
    verdict = fus.get("advisory_verdict") or fus.get("final_signal")
    chase = ext.get("chase_risk")
    return {
        "chief_verdict": verdict,
        "chief_action": _chief_action(str(verdict or ""), str(chase or "")),
        "orchestrator_score": fus.get("orchestrator_score"),
        "final_signal": fus.get("final_signal"),
        "conflict_detected": fus.get("conflict_detected"),
        "gate_reason": doc.get("gate_reason"),
        "advisory_reasons": fus.get("advisory_reasons"),
        "phoenix_signal": px.get("phoenix_signal") or px.get("signal"),
        "phoenix_score": px.get("score") or px.get("phoenix_score"),
        "pattern_name": pat.get("pattern_name") if isinstance(pat, dict) else pat,
        "stage_label": stage.get("label") if isinstance(stage, dict) else stage,
        "chase_risk": chase,
        "extension_flags": ext.get("flags"),
        "daily_change_5d_pct": metrics.get("daily_change_5d_pct"),
        "daily_change_10d_pct": metrics.get("daily_change_10d_pct"),
        "weekly_change_4w_pct": metrics.get("weekly_change_4w_pct"),
        "pct_above_sma20": metrics.get("pct_above_sma20"),
        "technical_signal": tech.get("signal"),
        "fundamental_score": fund_score,
        "fundamental_band": fund_band,
        "insider_signal": insider.get("signal"),
        "entry_price": (px.get("entry") or {}).get("entry_price"),
        "stop_price": (px.get("risk") or {}).get("stop_price"),
        "target_1": (px.get("risk") or {}).get("target_1"),
    }


def cmd_chief_summary(
    *,
    signal_date: Optional[str] = None,
    write: bool = True,
) -> Dict[str, Any]:
    """Aggregate Chief of Staff brief from watchlist analyze + per-ticker JSON."""
    sig = signal_date or _default_signal_date()
    wl_path = _watchlist_analyze_path(sig)
    scan_path = _scan_path(sig)
    brief_path = _brief_path(sig)
    md_path = _chief_markdown_path(sig)

    picks: List[Dict[str, Any]] = []
    meta: Dict[str, Any] = {}
    session: Dict[str, Any] = {}

    if wl_path.is_file():
        wl = json.loads(wl_path.read_text(encoding="utf-8"))
        meta = wl.get("meta") or {}
        for row in wl.get("results") or []:
            if str(row.get("phoenix_signal") or "").upper() != "BUY":
                continue
            tk = row.get("ticker")
            pick: Dict[str, Any] = {
                "ticker": tk,
                "sector": row.get("sector"),
                "phoenix_signal": row.get("phoenix_signal"),
                "chief_verdict": row.get("advisory_verdict"),
                "orchestrator_score": row.get("orchestrator_score"),
                "analyze_json_path": row.get("analyze_json_path"),
            }
            ap = row.get("analyze_json_path")
            if ap:
                full = ROOT / ap
                if full.is_file():
                    doc = json.loads(full.read_text(encoding="utf-8"))
                    pick.update(_pick_from_analyze(doc))
                    pick["chief_action"] = _chief_action(
                        str(pick.get("chief_verdict") or ""),
                        str(pick.get("chase_risk") or ""),
                    )
                    bd = ROOT / "data" / "output" / "research" / sig / f"{tk}_breakdown.md"
                    if bd.is_file():
                        pick["breakdown_path"] = str(bd.relative_to(ROOT))
            picks.append(pick)
    elif scan_path.is_file():
        scan = json.loads(scan_path.read_text(encoding="utf-8"))
        meta = {"signal_date": scan.get("signal_date"), "source": scan.get("source")}
        for row in scan.get("top_buys") or []:
            picks.append({**row, "chief_verdict": None, "chief_action": "Run full analyze first"})

    # Session backdrop from first available full analyze
    for pick in picks:
        ap = pick.get("analyze_json_path")
        if not ap:
            continue
        full = ROOT / ap
        if not full.is_file():
            continue
        doc = json.loads(full.read_text(encoding="utf-8"))
        for agent in ("macro", "market_summary", "geopolitics"):
            a = doc.get(agent) or {}
            if not a and isinstance(doc.get("agent_breakdown"), dict):
                agents = doc["agent_breakdown"].get("agents") or {}
                a = agents.get(agent) or {}
            if a:
                session[agent] = {
                    "signal": a.get("signal"),
                    "score": a.get("score"),
                    "summary": (a.get("summary") or "")[:200],
                }
        break

    strong = [p for p in picks if str(p.get("chief_verdict") or "").upper() in ("STRONG BUY", "BUY")]
    avoid = [p for p in picks if str(p.get("chief_verdict") or "").lower() == "avoid"]
    hold = [p for p in picks if str(p.get("chief_verdict") or "").upper() == "HOLD"]

    payload: Dict[str, Any] = {
        "ok": bool(picks),
        "command": "chief",
        "signal_date": sig,
        "meta": meta,
        "session_backdrop": session,
        "executive_summary": {
            "phoenix_buy_count": len(picks),
            "strong_buy_count": len(strong),
            "avoid_count": len(avoid),
            "hold_count": len(hold),
            "top_pick": strong[0]["ticker"] if strong else (picks[0]["ticker"] if picks else None),
            "headline": (
                f"{len(strong)} actionable after full agent counseling"
                f" ({len(avoid)} avoid, {len(hold)} hold)"
                if picks
                else "No BUY picks — run daily pipeline first"
            ),
        },
        "picks": picks,
        "paths": {
            "watchlist_analyze": str(wl_path.relative_to(ROOT)) if wl_path.is_file() else None,
            "buy_brief": str(brief_path.relative_to(ROOT)) if brief_path.is_file() else None,
            "buy_brief_scan": str(scan_path.relative_to(ROOT)) if scan_path.is_file() else None,
            "chief_markdown": str(md_path.relative_to(ROOT)) if md_path.is_file() else None,
        },
    }
    if not picks:
        payload["ok"] = False
        payload["error"] = f"No chief data for {sig}. Run: mts analyze --watchlist --fusion full --date {sig}"
    if write and picks:
        out = _chief_summary_path(sig)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")
        payload["chief_summary_path"] = str(out.relative_to(ROOT))
    return payload


def cmd_brief(
    *,
    signal_date: Optional[str] = None,
    top: int = 10,
    fusion: str = "phoenix-fa",
    trade_focus: bool = True,
    write: bool = True,
    skip_cached: bool = True,
) -> Dict[str, Any]:
    from pipelines.analyze import analyze_single
    from pipelines.watchlist import analyze_json_path, load_watchlist_from_master

    scan = cmd_scan(signal_date=signal_date, trade_focus=trade_focus, write=False)
    if not scan.get("ok"):
        return {**scan, "command": "brief"}

    sig = str(scan["signal_date"])
    rows, _meta = load_watchlist_from_master(
        signal_date=sig,
        signals=("BUY", "WATCH"),
        trade_focus_only=trade_focus,
    )
    pool = [r for r in rows if r.phoenix_signal == "BUY"] + [
        r for r in rows if r.phoenix_signal == "WATCH"
    ]
    pool = pool[: max(1, int(top))]

    ranked: List[Dict[str, Any]] = []
    errors: List[Dict[str, Any]] = []

    for row in pool:
        entry: Dict[str, Any] = {
            "ticker": row.ticker,
            "sector": row.sector,
            "phoenix_signal": row.phoenix_signal,
            "phoenix_score": row.phoenix_score,
            "status": "pending",
        }
        out_path = analyze_json_path(row.ticker, sig)
        if skip_cached and out_path.is_file():
            try:
                cached = json.loads(out_path.read_text(encoding="utf-8"))
                if str(cached.get("fusion_mode") or "") == fusion or fusion in (
                    "phoenix-fa",
                    "full",
                ):
                    entry.update(_fusion_summary(cached))
                    entry["status"] = "cached"
                    entry["analyze_json_path"] = str(out_path.relative_to(ROOT))
                    ranked.append(entry)
                    continue
            except (OSError, json.JSONDecodeError):
                pass

        try:
            doc = analyze_single(
                ticker=row.ticker,
                as_of_date=sig,
                fusion=fusion,
            )
            if not doc.get("ok", True):
                entry["status"] = "error"
                entry["error"] = doc.get("error", "analyze failed")
                errors.append(entry)
                continue
            entry.update(_fusion_summary(doc))
            entry["status"] = "ok"
            entry["analyze_json_path"] = doc.get("analyze_json_path")
            ranked.append(entry)
        except Exception as exc:
            entry["status"] = "error"
            entry["error"] = str(exc)
            errors.append(entry)

    ranked.sort(key=_rank_key)
    actionable = [
        r
        for r in ranked
        if str(r.get("final_signal") or "").lower() in ("bullish", "buy", "watch")
        or str(r.get("phoenix_signal") or "").upper() == "BUY"
    ]

    payload: Dict[str, Any] = {
        "ok": True,
        "command": "brief",
        "signal_date": sig,
        "fusion_mode": fusion,
        "trade_focus_only": trade_focus,
        "top_requested": top,
        "source": scan.get("source"),
        "scan_counts": scan.get("counts"),
        "ranked": ranked,
        "actionable": actionable[:10],
        "errors": errors,
        "summary": {
            "analyzed": sum(1 for r in ranked if r.get("status") in ("ok", "cached")),
            "errors": len(errors),
            "top_pick": ranked[0]["ticker"] if ranked else None,
            "buy_with_fa_agreement": sum(
                1
                for r in ranked
                if str(r.get("phoenix_signal") or "").upper() == "BUY"
                and not r.get("conflict_detected")
            ),
        },
    }
    if write:
        out = _brief_path(sig)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")
        payload["brief_path"] = str(out.relative_to(ROOT))
    return payload


def cmd_load(signal_date: Optional[str] = None) -> Dict[str, Any]:
    sig = signal_date or _default_signal_date()
    brief = _brief_path(sig)
    scan = _scan_path(sig)
    if brief.is_file():
        doc = json.loads(brief.read_text(encoding="utf-8"))
        doc["ok"] = True
        doc["command"] = "load"
        doc["brief_path"] = str(brief.relative_to(ROOT))
        return doc
    if scan.is_file():
        doc = json.loads(scan.read_text(encoding="utf-8"))
        doc["ok"] = True
        doc["command"] = "load"
        doc["scan_path"] = str(scan.relative_to(ROOT))
        doc["note"] = "Scan only — run brief for fusion deep-dive"
        return doc
    return {
        "ok": False,
        "command": "load",
        "signal_date": sig,
        "error": f"No buy brief for {sig}. Run: brief --date {sig}",
    }


def main(argv: Optional[List[str]] = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="action", required=True)

    ps = sub.add_parser("scan", help="Fast scan from master_pilot (no fusion runs)")
    ps.add_argument("--date", metavar="YYYY-MM-DD")
    ps.add_argument("--all-watch", action="store_true", help="Include all WATCH (not trade-focus)")
    ps.add_argument("--write", action="store_true")

    pb = sub.add_parser("brief", help="Scan + phoenix-fa/full fusion on top N tickers")
    pb.add_argument("--date", metavar="YYYY-MM-DD")
    pb.add_argument("--top", type=int, default=10)
    pb.add_argument("--fusion", default="phoenix-fa", choices=["phoenix-fa", "full"])
    pb.add_argument("--all-watch", action="store_true")
    pb.add_argument("--no-write", action="store_true")
    pb.add_argument("--force", action="store_true", help="Re-run fusion even if cached JSON exists")

    pl = sub.add_parser("load", help="Load saved brief or scan JSON")
    pl.add_argument("--date", metavar="YYYY-MM-DD")

    pc = sub.add_parser("chief", help="Chief of Staff summary (full agent counseling)")
    pc.add_argument("--date", metavar="YYYY-MM-DD")

    args = p.parse_args(argv)
    trade_focus = not getattr(args, "all_watch", False)

    if args.action == "scan":
        if args.date and not DATE_RE.match(args.date):
            print(json.dumps({"ok": False, "error": "invalid date"}))
            return 1
        result = cmd_scan(signal_date=args.date, trade_focus=trade_focus, write=args.write)
    elif args.action == "brief":
        if args.date and not DATE_RE.match(args.date):
            print(json.dumps({"ok": False, "error": "invalid date"}))
            return 1
        result = cmd_brief(
            signal_date=args.date,
            top=args.top,
            fusion=args.fusion,
            trade_focus=trade_focus,
            write=not args.no_write,
            skip_cached=not args.force,
        )
    elif args.action == "chief":
        if args.date and not DATE_RE.match(args.date):
            print(json.dumps({"ok": False, "error": "invalid date"}))
            return 1
        result = cmd_chief_summary(signal_date=args.date, write=True)
    else:
        if args.date and not DATE_RE.match(args.date):
            print(json.dumps({"ok": False, "error": "invalid date"}))
            return 1
        result = cmd_load(signal_date=args.date)

    print(json.dumps(result, indent=2, default=str))
    return 0 if result.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
