"""Trade planner, exit advice, and journal scorecard for Trading Desk."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any, Dict, List, Optional

from pipelines.desk import _find_master_pilot, derive_market_state
from pipelines.desk_store import load_desk_config, load_state


def _candidate_row(signal_date: str, ticker: str) -> Optional[Dict[str, Any]]:
    mp = _find_master_pilot(signal_date)
    if mp is None:
        return None
    import json

    doc = json.loads(mp.read_text(encoding="utf-8"))
    row = (doc.get("tickers") or {}).get(ticker.upper())
    return row if isinstance(row, dict) else None


def _last_close(ticker: str, as_of: Optional[date] = None) -> Optional[float]:
    """
    Prefer a fresh IB Gateway live price (updated by the read-only positions
    poller, <=2min old) over yesterday's Polygon close — only for today, since
    a historical as_of date should stay on the point-in-time EOD series.
    """
    if as_of is None or as_of == date.today():
        try:
            from pipelines.ib_positions import live_price_for

            live = live_price_for(ticker)
            if live:
                return live
        except Exception:
            pass
    try:
        from agents.portfolio.data_provider import PriceDataProvider

        provider = PriceDataProvider()
        daily = provider.get_daily(ticker.upper(), as_of or date.today())
        if daily is None or daily.empty:
            return None
        return round(float(daily["Close"].iloc[-1]), 4)
    except Exception:
        return None


def compute_trade_plan(
    ticker: str,
    signal_date: Optional[str] = None,
    *,
    account_size: Optional[float] = None,
    risk_pct: Optional[float] = None,
) -> Dict[str, Any]:
    """Minervini-style position size: (account × risk%) / (entry − stop)."""
    sig = signal_date or date.today().isoformat()
    cfg = load_desk_config()
    acct = float(account_size if account_size is not None else cfg.get("account_size") or 13500)
    risk = float(risk_pct if risk_pct is not None else cfg.get("risk_pct_per_trade") or 0.01)

    row = _candidate_row(sig, ticker)
    if row is None:
        return {"ok": False, "ticker": ticker.upper(), "signal_date": sig, "error": "Ticker not in master_pilot"}

    entry = row.get("entry_price")
    stop = row.get("stop_price")
    target = row.get("target_t1") or row.get("backtest_target_price")

    if entry is None:
        return {"ok": False, "ticker": ticker.upper(), "error": "No entry price on signal row"}

    entry_f = float(entry)
    stop_f = float(stop) if stop is not None else round(entry_f * 0.925, 4)
    target_f = float(target) if target is not None else round(entry_f * 1.08, 4)

    risk_per_share = max(entry_f - stop_f, entry_f * 0.001)
    capital_at_risk = acct * risk
    shares = int(capital_at_risk / risk_per_share)
    if shares < 1:
        shares = 0

    position_value = round(shares * entry_f, 2)
    max_name = acct * float(cfg.get("max_single_name_pct") or 0.10)
    capped = position_value > max_name
    if capped and entry_f > 0:
        shares = int(max_name / entry_f)
        position_value = round(shares * entry_f, 2)

    upside = target_f - entry_f
    rr = round(upside / risk_per_share, 2) if risk_per_share > 0 else None

    from pipelines.desk import _regime_components

    regime = _regime_components(date.fromisoformat(sig))
    exposure_pct = int(regime.get("exposure_pct") or 100)
    deployable = round(acct * exposure_pct / 100.0, 2)

    state = load_state()
    open_risk = 0.0
    for p in state.get("open_positions") or []:
        ep = float(p.get("entry_price") or 0)
        sp = float(p.get("stop_price") or ep * 0.925)
        open_risk += max(ep - sp, 0) * float(p.get("shares") or 0)

    new_risk = risk_per_share * shares
    portfolio_heat_pct = round((open_risk + new_risk) / acct * 100.0, 2) if acct else 0.0

    return {
        "ok": True,
        "schema_version": "1.0",
        "ticker": ticker.upper(),
        "signal_date": sig,
        "generated_at": datetime.utcnow().isoformat() + "Z",
        "account_size": acct,
        "risk_pct_per_trade": risk,
        "regime": {
            "state": regime.get("state"),
            "exposure_pct": exposure_pct,
            "deployable_capital": deployable,
        },
        "setup": {
            "sector": row.get("sector"),
            "phoenix_signal": row.get("phoenix_signal"),
            "phoenix_score": row.get("phoenix_score"),
            "pattern_name": row.get("pattern_name"),
            "chase_risk": row.get("chase_risk"),
        },
        "levels": {
            "entry_price": entry_f,
            "stop_price": stop_f,
            "target_price": target_f,
            "risk_per_share": round(risk_per_share, 4),
            "reward_risk": rr,
        },
        "sizing": {
            "shares": shares,
            "position_value": position_value,
            "dollar_risk": round(new_risk, 2),
            "pct_of_account": round(position_value / acct * 100.0, 2) if acct else 0,
            "capped_by_single_name": capped,
            "portfolio_heat_pct": portfolio_heat_pct,
        },
        "advice": _plan_advice(shares, exposure_pct, row.get("chase_risk")),
    }


def _plan_advice(shares: int, exposure_pct: int, chase_risk: Optional[str]) -> str:
    if exposure_pct == 0:
        return "Regime correction — no new buys; stay in cash."
    if shares <= 0:
        return "Size rounds to zero — widen stop or increase account/risk budget."
    chase = (chase_risk or "").lower()
    if chase in ("elevated", "high", "severe"):
        return "Elevated extension — half size or wait for pullback."
    if exposure_pct == 50:
        return "Under pressure — half exposure; size is already regime-scaled mentally."
    return "Plan within 1% account risk; confirm stop before entry."


def evaluate_exit(position: Dict[str, Any], last_price: Optional[float]) -> Dict[str, Any]:
    """Simple exit rules: stop breach, target hit, 2R partial, trail advisory."""
    entry = float(position.get("entry_price") or 0)
    stop_is_assumed = position.get("stop_price") is None
    stop = float(position.get("stop_price") or entry * 0.925)
    target_is_assumed = position.get("target_price") is None
    target = float(position.get("target_price") or entry * 1.08)
    price = last_price if last_price is not None else entry
    shares = float(position.get("shares") or 0)

    risk = max(entry - stop, entry * 0.001)
    pnl_pct = round((price / entry - 1) * 100.0, 2) if entry else 0.0
    pnl_dollars = round((price - entry) * shares, 2)
    r_now = round((price - entry) / risk, 2) if risk else 0.0

    action = "hold"
    reason = "Within plan — monitor stop and target."
    urgency = "low"

    if price <= stop:
        action = "exit_stop"
        reason = "Price at or below stop — exit full position."
        urgency = "high"
    elif price >= target:
        action = "exit_target"
        reason = "Target reached — take profit or trail remainder."
        urgency = "medium"
    elif r_now >= 2.0:
        action = "trim_half"
        reason = "Up 2R+ — consider selling half and moving stop to breakeven."
        urgency = "medium"
    elif r_now >= 1.0:
        action = "trail"
        reason = "Up 1R+ — tighten stop to breakeven or MA10 trail."
        urgency = "low"

    try:
        entry_d = date.fromisoformat(str(position.get("entry_date"))[:10])
        days_held = (date.today() - entry_d).days
    except ValueError:
        days_held = None

    if stop_is_assumed and action == "exit_stop":
        reason = "No stop set — price is below the 7.5% default assumption. Set a real stop."

    return {
        "last_price": price,
        "pnl_pct": pnl_pct,
        "pnl_dollars": pnl_dollars,
        "r_multiple": r_now,
        "days_held": days_held,
        "action": action,
        "reason": reason,
        "urgency": urgency,
        "stop_is_assumed": stop_is_assumed,
        "target_is_assumed": target_is_assumed,
        "stop_price_used": round(stop, 4),
        "target_price_used": round(target, 4),
    }


def build_positions_board(as_of: Optional[date] = None) -> Dict[str, Any]:
    state = load_state()
    cfg = load_desk_config()
    acct = float(cfg.get("account_size") or 13500)
    as_of = as_of or date.today()

    ib_snapshot = None
    if as_of == date.today():
        try:
            from pipelines.ib_positions import read_ib_positions_snapshot

            ib_snapshot = read_ib_positions_snapshot()
        except Exception:
            ib_snapshot = None
    ib_tickers = {
        str(r.get("ticker") or "").upper() for r in (ib_snapshot or {}).get("positions", [])
    }

    enriched: List[Dict[str, Any]] = []
    total_value = 0.0
    total_risk = 0.0

    for pos in state.get("open_positions") or []:
        ticker = str(pos.get("ticker") or "").upper()
        last = _last_close(ticker, as_of)
        exit_view = evaluate_exit(pos, last)
        exit_view["price_source"] = "ib_live" if ticker in ib_tickers else "polygon_eod"
        shares = float(pos.get("shares") or 0)
        mv = round((last or float(pos.get("entry_price") or 0)) * shares, 2)
        total_value += mv
        entry = float(pos.get("entry_price") or 0)
        stop = float(pos.get("stop_price") or entry * 0.925)
        total_risk += max(entry - stop, 0) * shares
        enriched.append({**pos, "market_value": mv, "exit_advice": exit_view})

    return {
        "ok": True,
        "schema_version": "1.0",
        "as_of": as_of.isoformat(),
        "config": cfg,
        "broker_feed": {
            "connected": bool(ib_snapshot),
            "as_of": (ib_snapshot or {}).get("as_of"),
            "account": (ib_snapshot or {}).get("account"),
            "cash": (ib_snapshot or {}).get("cash"),
        },
        "summary": {
            "open_count": len(enriched),
            "total_market_value": round(total_value, 2),
            "portfolio_heat_pct": round(total_risk / acct * 100.0, 2) if acct else 0,
            # Real broker cash when the feed is live, else a rough estimate off
            # the fixed account_size config (which won't reflect actual cash).
            "cash_approx": (
                (ib_snapshot or {}).get("cash", {}).get("total_cash_value")
                if ib_snapshot
                else round(acct - total_value, 2)
            ),
        },
        "positions": enriched,
        "state_path": str(state.get("path") or ""),
    }


def build_journal_scorecard() -> Dict[str, Any]:
    state = load_state()
    closed: List[Dict[str, Any]] = list(state.get("closed_trades") or [])
    cfg = load_desk_config()
    track = None
    try:
        from pipelines.desk import signal_track_record

        track = signal_track_record()
    except Exception:
        pass

    wins = [t for t in closed if (t.get("pnl_dollars") or 0) > 0]
    losses = [t for t in closed if (t.get("pnl_dollars") or 0) < 0]
    total_pnl = round(sum(float(t.get("pnl_dollars") or 0) for t in closed), 2)
    win_rate = round(len(wins) / len(closed) * 100.0, 1) if closed else None
    avg_win = round(sum(float(t.get("pnl_dollars") or 0) for t in wins) / len(wins), 2) if wins else None
    avg_loss = round(sum(float(t.get("pnl_dollars") or 0) for t in losses) / len(losses), 2) if losses else None
    expectancy = None
    if closed and win_rate is not None:
        wr = len(wins) / len(closed)
        expectancy = round(wr * (avg_win or 0) + (1 - wr) * (avg_loss or 0), 2)

    signal_precision = None
    if track:
        tier = (track.get("tiers") or {}).get("phoenix_buy") or {}
        signal_precision = tier.get("precision_pct")

    drift_note = None
    if signal_precision is not None and win_rate is not None:
        drift = round(win_rate - float(signal_precision), 1)
        drift_note = f"Live win rate vs backtest Phoenix BUY precision: {drift:+.1f} pp"

    return {
        "ok": True,
        "schema_version": "1.0",
        "config": cfg,
        "closed_count": len(closed),
        "scorecard": {
            "total_pnl": total_pnl,
            "win_rate_pct": win_rate,
            "avg_win": avg_win,
            "avg_loss": avg_loss,
            "expectancy_per_trade": expectancy,
            "signal_precision_backtest_pct": signal_precision,
            "drift_note": drift_note,
        },
        "recent_trades": list(reversed(closed[-20:])),
        "track_record": track,
    }
