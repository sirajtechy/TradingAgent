"""Read-only IB Gateway / TWS live portfolio feed for the Trading Desk.

Every connection here is opened with ``readonly=True`` — IB Gateway itself
refuses order-related requests from a readonly client, so this module cannot
place, modify, or cancel orders even if a caller tried to. It only ever reads
positions/portfolio and disconnects.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional

from paths import OUTPUT_DIR

IB_HOST = "127.0.0.1"
IB_PORT = 4001  # IB Gateway live-trading API port (4002 would be paper)
IB_CLIENT_ID = 9989  # distinct from any manual TWS/Gateway session
IB_LIVE_POSITIONS_PATH = OUTPUT_DIR / "desk" / "ib_live_positions.json"


def _now_iso() -> str:
    return datetime.utcnow().replace(microsecond=0).isoformat() + "Z"


def fetch_ib_positions(
    *,
    host: str = IB_HOST,
    port: int = IB_PORT,
    client_id: int = IB_CLIENT_ID,
    timeout: float = 8.0,
) -> Dict[str, Any]:
    """
    Connect read-only, pull the live portfolio, disconnect. No orders, ever.

    Returns
    -------
    {"ok": bool, "as_of": iso ts, "account": str | None,
     "positions": [{ticker, qty, avg_cost, last_price, market_value,
                     unrealized_pnl, unrealized_pnl_pct, realized_pnl}],
     "error": str | None}
    """
    try:
        from ib_insync import IB
    except ImportError:
        return {
            "ok": False,
            "as_of": _now_iso(),
            "positions": [],
            "error": "ib_insync not installed — pip install '.[broker]'",
        }

    ib = IB()
    try:
        ib.connect(host, port, clientId=client_id, timeout=timeout, readonly=True)
    except Exception as e:
        return {
            "ok": False,
            "as_of": _now_iso(),
            "positions": [],
            "error": f"{type(e).__name__}: {e}",
        }

    try:
        ib.sleep(2)  # portfolio/account values stream in asynchronously after connect
        items = ib.portfolio()
        account: Optional[str] = items[0].account if items else None

        # Account summary (cash, net liq, buying power) — read-only, no orders.
        summary_tags = ("TotalCashValue", "NetLiquidation", "BuyingPower", "GrossPositionValue")
        cash: Dict[str, float] = {}
        try:
            for row in ib.accountSummary():
                if row.tag in summary_tags and row.currency == "USD":
                    cash[row.tag] = float(row.value)
                    if account is None:
                        account = row.account
        except Exception:
            pass

        rows: List[Dict[str, Any]] = []
        for p in items:
            avg_cost = float(p.averageCost or 0)
            qty = float(p.position or 0)
            unrealized_pct = (
                round(p.unrealizedPNL / (avg_cost * qty) * 100.0, 2)
                if avg_cost and qty
                else None
            )
            rows.append(
                {
                    "ticker": p.contract.symbol,
                    "qty": qty,
                    "avg_cost": round(avg_cost, 4),
                    "last_price": round(float(p.marketPrice or 0), 4),
                    "market_value": round(float(p.marketValue or 0), 2),
                    "unrealized_pnl": round(float(p.unrealizedPNL or 0), 2),
                    "unrealized_pnl_pct": unrealized_pct,
                    "realized_pnl": round(float(p.realizedPNL or 0), 2),
                }
            )
        return {
            "ok": True,
            "as_of": _now_iso(),
            "account": account,
            "cash": {
                "total_cash_value": cash.get("TotalCashValue"),
                "net_liquidation": cash.get("NetLiquidation"),
                "buying_power": cash.get("BuyingPower"),
                "gross_position_value": cash.get("GrossPositionValue"),
            },
            "positions": rows,
            "error": None,
        }
    except Exception as e:
        return {"ok": False, "as_of": _now_iso(), "positions": [], "error": f"{type(e).__name__}: {e}"}
    finally:
        ib.disconnect()


def write_ib_positions_snapshot(payload: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Fetch (if not given) and write the live snapshot to disk for the desk to read."""
    import json

    payload = payload if payload is not None else fetch_ib_positions()
    IB_LIVE_POSITIONS_PATH.parent.mkdir(parents=True, exist_ok=True)
    IB_LIVE_POSITIONS_PATH.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    payload = dict(payload)
    payload["output_path"] = str(IB_LIVE_POSITIONS_PATH)
    return payload


def read_ib_positions_snapshot(max_age_seconds: float = 120.0) -> Optional[Dict[str, Any]]:
    """Read the on-disk snapshot if it exists, is ok, and is fresh enough."""
    import json

    if not IB_LIVE_POSITIONS_PATH.is_file():
        return None
    try:
        doc = json.loads(IB_LIVE_POSITIONS_PATH.read_text(encoding="utf-8"))
    except Exception:
        return None
    if not doc.get("ok"):
        return None
    as_of = doc.get("as_of")
    if not as_of:
        return None
    try:
        age = (datetime.utcnow() - datetime.fromisoformat(str(as_of).replace("Z", ""))).total_seconds()
    except ValueError:
        return None
    if age > max_age_seconds:
        return None
    return doc


def live_price_for(ticker: str, max_age_seconds: float = 120.0) -> Optional[float]:
    """Fresh IB last price for a ticker, or None if unavailable/stale."""
    snap = read_ib_positions_snapshot(max_age_seconds=max_age_seconds)
    if not snap:
        return None
    ticker = ticker.upper().strip()
    for row in snap.get("positions") or []:
        if str(row.get("ticker") or "").upper() == ticker:
            price = row.get("last_price")
            return float(price) if price else None
    return None
