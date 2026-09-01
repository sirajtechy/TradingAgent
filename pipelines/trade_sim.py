"""
Trade simulation pipeline — turn labeled Phoenix BUY/WATCH signals into
simulated trades and an expectancy report.

Reads reconciled signals across ``master_pilot.json`` runs (same discovery as
``./bin/mts export``), pulls forward daily bars from Polygon, simulates each
trade with ``core.evaluation.trade_sim``, and writes
``data/output/trading_runs/pnl/trade_outcomes_<from>_<to>.json`` plus a
``latest.json`` pointer for the Research Lab.
"""

from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence

import pandas as pd

from core.evaluation.expectancy import build_expectancy_report, format_report_text
from core.evaluation.trade_sim import ExecutionAssumptions, TradeOutcome, simulate_trade
from core.io.export import reconcile_signals
from core.paths import ROOT, TRADING_RUNS_DIR

PNL_DIR = TRADING_RUNS_DIR / "pnl"
LATEST_POINTER = PNL_DIR / "latest.json"
BAR_BUFFER_DAYS = 7

BarFetcher = Callable[[str, date, date], Optional[pd.DataFrame]]


@dataclass
class TradeSimResult:
    report: Dict[str, Any]
    outcomes: List[TradeOutcome] = field(default_factory=list)
    output_path: Optional[Path] = None

    @property
    def text(self) -> str:
        return format_report_text(self.report)


def _polygon_fetcher() -> BarFetcher:
    from agents.polygon_data import PolygonClient

    client = PolygonClient()
    if not client.is_available():
        raise RuntimeError("POLYGON_API_KEY missing — trade simulation needs forward daily bars.")

    def fetch(ticker: str, start: date, end: date) -> Optional[pd.DataFrame]:
        try:
            return client.fetch_daily_between(ticker, start, end)
        except Exception:
            return None

    return fetch


def _f(x: Any) -> Optional[float]:
    try:
        return None if x is None else float(x)
    except (TypeError, ValueError):
        return None


def simulate_signal_rows(
    rows: Sequence[Dict[str, Any]],
    *,
    assumptions: ExecutionAssumptions,
    fetch_bars: BarFetcher,
    workers: int = 8,
) -> List[TradeOutcome]:
    """Simulate each reconciled signal row (needs ticker, signal_date, entry_price, stop_price, target_t1)."""

    def one(row: Dict[str, Any]) -> TradeOutcome:
        sig = date.fromisoformat(str(row["signal_date"])[:10])
        end = sig + timedelta(days=assumptions.max_holding_days + BAR_BUFFER_DAYS)
        bars = fetch_bars(str(row["ticker"]), sig, end)
        return simulate_trade(
            ticker=str(row["ticker"]),
            signal_date=sig,
            bars=bars,
            signal_close=_f(row.get("entry_price")),
            stop_price=_f(row.get("stop_price")),
            target_price=_f(row.get("target_t1")),
            assumptions=assumptions,
            meta={
                "sector": row.get("sector"),
                "phoenix_signal": row.get("phoenix_signal"),
                "phoenix_score": _f(row.get("phoenix_score")),
                "fusion_final_signal": row.get("fusion_final_signal"),
                "fusion_orchestrator_score": _f(row.get("fusion_orchestrator_score")),
                "chase_risk": row.get("chase_risk"),
                "pattern_name": row.get("pattern_name"),
                "target_hit_label": row.get("target_hit"),
                "source_json": row.get("source_json"),
            },
        )

    if not rows:
        return []
    w = max(1, min(int(workers), len(rows)))
    if w == 1:
        return [one(r) for r in rows]
    out: List[Optional[TradeOutcome]] = [None] * len(rows)
    with ThreadPoolExecutor(max_workers=w) as pool:
        futs = {pool.submit(one, r): i for i, r in enumerate(rows)}
        for fut in as_completed(futs):
            out[futs[fut]] = fut.result()
    return [o for o in out if o is not None]


def _mature_only(rows: Sequence[Dict[str, Any]], max_holding_days: int, today: date) -> List[Dict[str, Any]]:
    """Drop signals whose holding window has not fully elapsed yet (avoids open-trade bias)."""
    keep: List[Dict[str, Any]] = []
    for r in rows:
        sig = date.fromisoformat(str(r["signal_date"])[:10])
        if sig + timedelta(days=max_holding_days + 1) <= today:
            keep.append(r)
    return keep


def run_trade_sim(
    *,
    date_from: date,
    date_to: date,
    signals: Sequence[str] = ("BUY",),
    assumptions: Optional[ExecutionAssumptions] = None,
    risk_per_trade_pct: float = 1.0,
    include_archive: bool = True,
    include_immature: bool = False,
    workers: int = 8,
    fetch_bars: Optional[BarFetcher] = None,
    output_dir: Optional[Path] = None,
    write: bool = True,
    today: Optional[date] = None,
) -> TradeSimResult:
    a = assumptions or ExecutionAssumptions()
    rec = reconcile_signals(
        date_from=date_from,
        date_to=date_to,
        signals=signals,
        include_archive=include_archive,
    )
    rows = list(rec.signals)
    skipped_immature = 0
    if not include_immature:
        mature = _mature_only(rows, a.max_holding_days, today or date.today())
        skipped_immature = len(rows) - len(mature)
        rows = mature

    fetcher = fetch_bars or _polygon_fetcher()
    outcomes = simulate_signal_rows(rows, assumptions=a, fetch_bars=fetcher, workers=workers)

    meta = {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "date_from": date_from.isoformat(),
        "date_to": date_to.isoformat(),
        "signals_filter": sorted({s.upper() for s in signals}),
        "sources_scanned": rec.summary.get("sources_scanned"),
        "signals_reconciled": rec.summary.get("signals_deduped"),
        "skipped_immature": skipped_immature,
        "signal_dates": rec.summary.get("signal_dates"),
        "bars_source": "polygon" if fetch_bars is None else "custom",
        "no_lookahead_statement": (
            "Entries fill on the first session after signal_date; exits use only bars after entry. "
            "Signals whose holding window has not elapsed are excluded unless include_immature."
        ),
    }
    report = build_expectancy_report(
        [o.to_dict() for o in outcomes],
        assumptions=a.to_dict(),
        risk_per_trade_pct=risk_per_trade_pct,
        meta=meta,
    )

    out_path: Optional[Path] = None
    if write:
        out_dir = output_dir or PNL_DIR
        out_dir.mkdir(parents=True, exist_ok=True)
        tag = "_".join(s.lower() for s in meta["signals_filter"]) or "all"
        out_path = out_dir / f"trade_outcomes_{tag}_{date_from.isoformat()}_{date_to.isoformat()}.json"
        out_path.write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")
        pointer = out_dir / "latest.json"
        try:
            rel = str(out_path.relative_to(ROOT)).replace("\\", "/")
        except ValueError:
            rel = str(out_path)
        pointer.write_text(
            json.dumps({"latest": rel, "generated_at": meta["generated_at"]}, indent=2),
            encoding="utf-8",
        )
    return TradeSimResult(report=report, outcomes=outcomes, output_path=out_path)
