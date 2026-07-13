"""Local JSON store for Trading Desk open positions and closed journal."""

from __future__ import annotations

import json
import uuid
from copy import deepcopy
from datetime import date, datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from paths import ROOT

DESK_CONFIG_PATH = ROOT / "data" / "config" / "desk_trading.json"
DESK_STATE_PATH = ROOT / "data" / "portfolio" / "desk_state.json"


def _now_iso() -> str:
    return datetime.utcnow().replace(microsecond=0).isoformat() + "Z"


def load_desk_config() -> Dict[str, Any]:
    if DESK_CONFIG_PATH.is_file():
        return json.loads(DESK_CONFIG_PATH.read_text(encoding="utf-8"))
    return {
        "schema_version": "1.0",
        "account_size": 13500,
        "risk_pct_per_trade": 0.01,
        "max_open_positions": 5,
        "max_single_name_pct": 0.10,
    }


def load_state() -> Dict[str, Any]:
    if DESK_STATE_PATH.is_file():
        return json.loads(DESK_STATE_PATH.read_text(encoding="utf-8"))
    return {
        "schema_version": "1.0",
        "updated_at": _now_iso(),
        "open_positions": [],
        "closed_trades": [],
    }


def save_state(state: Dict[str, Any]) -> Dict[str, Any]:
    state = deepcopy(state)
    state["updated_at"] = _now_iso()
    DESK_STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    DESK_STATE_PATH.write_text(json.dumps(state, indent=2), encoding="utf-8")
    state["path"] = str(DESK_STATE_PATH)
    return state


def open_position(
    *,
    ticker: str,
    shares: float,
    entry_price: float,
    stop_price: Optional[float],
    target_price: Optional[float],
    signal_date: str,
    thesis: str = "",
    sector: str = "",
    entry_date: Optional[str] = None,
    broker_synced: bool = False,
) -> Dict[str, Any]:
    state = load_state()
    cfg = load_desk_config()
    ticker = ticker.upper().strip()
    open_list: List[Dict[str, Any]] = state.setdefault("open_positions", [])

    if any(p.get("ticker") == ticker for p in open_list):
        return {"ok": False, "error": f"{ticker} already open"}

    max_pos = int(cfg.get("max_open_positions") or 5)
    if len(open_list) >= max_pos:
        return {"ok": False, "error": f"Max open positions ({max_pos}) reached"}

    pos = {
        "id": str(uuid.uuid4())[:8],
        "ticker": ticker,
        "sector": sector,
        "shares": round(float(shares), 4),
        "entry_date": entry_date or date.today().isoformat(),
        "entry_price": round(float(entry_price), 4),
        "stop_price": round(float(stop_price), 4) if stop_price else None,
        "target_price": round(float(target_price), 4) if target_price else None,
        "signal_date": signal_date,
        "thesis": thesis.strip(),
        "status": "open",
        # True when entry_price/shares came from the IB portfolio feed rather
        # than a manually journaled trade plan — stop/target are still yours
        # to set, IB doesn't report intended risk levels.
        "broker_synced": broker_synced,
    }
    open_list.append(pos)
    save_state(state)
    return {"ok": True, "position": pos}


def close_position(
    position_id: str,
    *,
    exit_price: float,
    exit_reason: str,
    notes: str = "",
) -> Dict[str, Any]:
    state = load_state()
    open_list: List[Dict[str, Any]] = state.setdefault("open_positions", [])
    closed: List[Dict[str, Any]] = state.setdefault("closed_trades", [])

    idx = next((i for i, p in enumerate(open_list) if p.get("id") == position_id), None)
    if idx is None:
        return {"ok": False, "error": f"Position {position_id} not found"}

    pos = open_list.pop(idx)
    entry = float(pos["entry_price"])
    shares = float(pos["shares"])
    exit_p = float(exit_price)
    pnl = round((exit_p - entry) * shares, 2)
    pnl_pct = round((exit_p / entry - 1) * 100.0, 2) if entry else 0.0
    risk = (entry - float(pos["stop_price"])) * shares if pos.get("stop_price") else None
    r_multiple = round(pnl / risk, 2) if risk and risk > 0 else None

    try:
        entry_d = date.fromisoformat(str(pos["entry_date"])[:10])
        hold_days = (date.today() - entry_d).days
    except ValueError:
        hold_days = None

    trade = {
        **pos,
        "status": "closed",
        "exit_date": date.today().isoformat(),
        "exit_price": round(exit_p, 4),
        "exit_reason": exit_reason.strip() or "manual",
        "notes": notes.strip(),
        "pnl_dollars": pnl,
        "pnl_pct": pnl_pct,
        "r_multiple": r_multiple,
        "hold_days": hold_days,
        "closed_at": _now_iso(),
    }
    closed.append(trade)
    save_state(state)
    return {"ok": True, "trade": trade}
