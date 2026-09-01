"""pipelines.trade_sim — reconciled master_pilot rows → simulated trades (offline)."""

from __future__ import annotations

import json
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

import core.io.export as export_mod
import pipelines.trade_sim as ts
from core.evaluation.trade_sim import EXIT_NO_DATA, EXIT_STOP, EXIT_TARGET, ExecutionAssumptions


def _master(path: Path, signal_date: str, tickers: dict) -> None:
    path.mkdir(parents=True, exist_ok=True)
    (path / "master_pilot.json").write_text(
        json.dumps({"manifest": {"signal_date": signal_date}, "tickers": tickers}), encoding="utf-8"
    )


def _bars(sig: date, rows):
    idx = []
    d = sig
    while len(idx) < len(rows):
        if d.weekday() < 5:
            idx.append(pd.Timestamp(d))
        d += timedelta(days=1)
    return pd.DataFrame(rows, columns=["Open", "High", "Low", "Close"], index=idx)


def _point_runs_at(tmp_path: Path, monkeypatch) -> Path:
    runs = tmp_path / "trading_runs"
    monkeypatch.setattr(export_mod, "ROOT", tmp_path)
    monkeypatch.setattr(export_mod, "TRADING_RUNS_DIR", runs)
    return runs


def test_run_trade_sim_end_to_end(tmp_path, monkeypatch):
    runs = _point_runs_at(tmp_path, monkeypatch)
    sig = "2026-03-02"
    _master(
        runs / f"unified_master_{sig}",
        sig,
        {
            "AAA": {"phoenix_signal": "BUY", "sector": "tech", "phoenix_score": 82, "chase_risk": "LOW",
                    "entry_price": 100.0, "stop_price": 95.0, "target_t1": 110.0},
            "BBB": {"phoenix_signal": "BUY", "sector": "energy", "phoenix_score": 61, "chase_risk": "HIGH",
                    "entry_price": 50.0, "stop_price": 47.0, "target_t1": 55.0},
            "CCC": {"phoenix_signal": "BUY", "sector": "tech", "phoenix_score": 70,
                    "entry_price": 20.0, "stop_price": 19.0, "target_t1": 22.0},
            "DDD": {"phoenix_signal": "WATCH", "sector": "tech", "entry_price": 10.0},
            "EEE": {"phoenix_signal": "BUY", "error": "boom"},
        },
    )
    sd = date.fromisoformat(sig)
    data = {
        "AAA": _bars(sd, [(99, 101, 98, 100), (100, 103, 99, 102), (102, 111, 101, 109)]),
        "BBB": _bars(sd, [(50, 51, 49, 50), (50, 51, 49, 50), (49, 50, 46, 47)]),
        "CCC": None,
    }
    calls = []

    def fetch(ticker, start, end):
        calls.append((ticker, start, end))
        return data.get(ticker)

    res = ts.run_trade_sim(
        date_from=sd,
        date_to=sd,
        signals=("BUY",),
        assumptions=ExecutionAssumptions(slippage_bps=0.0),
        fetch_bars=fetch,
        output_dir=tmp_path / "pnl",
        workers=2,
        today=date(2026, 6, 1),
    )

    assert sorted(c[0] for c in calls) == ["AAA", "BBB", "CCC"]
    assert all(c[1] == sd for c in calls)
    by = {o.ticker: o for o in res.outcomes}
    assert by["AAA"].exit_reason == EXIT_TARGET
    assert by["BBB"].exit_reason == EXIT_STOP
    assert by["CCC"].exit_reason == EXIT_NO_DATA
    assert by["AAA"].meta["sector"] == "tech" and by["AAA"].meta["chase_risk"] == "LOW"

    rep = res.report
    assert rep["signals_total"] == 3 and rep["trades_filled"] == 2 and rep["trades_unfilled"] == 1
    assert rep["meta"]["signals_reconciled"] == 3 and rep["meta"]["skipped_immature"] == 0
    assert rep["meta"]["bars_source"] == "custom"
    assert set(rep["by_sector"]) == {"tech", "energy"}
    assert rep["verdict"]["label"] == "insufficient_sample"

    assert res.output_path is not None and res.output_path.is_file()
    written = json.loads(res.output_path.read_text())
    assert written["trades_filled"] == 2
    pointer = json.loads((tmp_path / "pnl" / "latest.json").read_text())
    assert pointer["latest"].endswith(res.output_path.name)
    assert "expectancy" in res.text


def test_immature_signals_are_skipped_unless_requested(tmp_path, monkeypatch):
    runs = _point_runs_at(tmp_path, monkeypatch)
    sig = "2026-03-02"
    _master(runs / f"unified_master_{sig}", sig,
            {"AAA": {"phoenix_signal": "BUY", "entry_price": 100.0, "stop_price": 95.0, "target_t1": 110.0}})
    sd = date.fromisoformat(sig)
    fetch = lambda t, s, e: None  # noqa: E731

    res = ts.run_trade_sim(date_from=sd, date_to=sd, fetch_bars=fetch, write=False, today=sd + timedelta(days=5))
    assert res.report["signals_total"] == 0 and res.report["meta"]["skipped_immature"] == 1

    res2 = ts.run_trade_sim(
        date_from=sd, date_to=sd, fetch_bars=fetch, write=False, today=sd + timedelta(days=5), include_immature=True
    )
    assert res2.report["signals_total"] == 1 and res2.report["trades_unfilled"] == 1


def test_polygon_fetcher_requires_key(monkeypatch):
    import agents.polygon_data as pdmod

    monkeypatch.setattr(pdmod, "POLYGON_API_KEY", "")
    try:
        ts._polygon_fetcher()
    except RuntimeError as exc:
        assert "POLYGON_API_KEY" in str(exc)
    else:  # pragma: no cover
        raise AssertionError("expected RuntimeError without POLYGON_API_KEY")
