#!/usr/bin/env python3
"""Compare master_pilot Excel rows against live Polygon snapshot prices."""

from __future__ import annotations

import argparse
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parent.parent.parent


def _load_env() -> None:
    env = ROOT / ".env"
    if env.is_file():
        for line in env.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


def _live_price(ticker: str, api_key: str) -> dict:
    url = f"https://api.polygon.io/v2/snapshot/locale/us/markets/stocks/tickers/{ticker.upper()}"
    r = requests.get(url, params={"apiKey": api_key}, timeout=20)
    if r.status_code != 200:
        return {"error": f"HTTP {r.status_code}"}
    t = r.json().get("ticker") or {}
    day = t.get("day") or {}
    prev = t.get("prevDay") or {}
    lt = t.get("lastTrade") or {}
    lq = t.get("lastQuote") or {}
    # Prefer today's session price, then last trade, mid quote, prev close
    px = day.get("c") or lt.get("p") or lq.get("p") or prev.get("c")
    bid = lq.get("p") if lq else None
    return {
        "live_price": float(px) if px is not None else None,
        "day_open": day.get("o"),
        "day_high": day.get("h"),
        "day_low": day.get("l"),
        "day_volume": day.get("v"),
        "prev_close": prev.get("c"),
        "last_trade": lt.get("p"),
        "as_of": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("xlsx", type=Path)
    parser.add_argument("--output", type=Path, default=None)
    parser.add_argument("--rate-limit", type=float, default=4.0)
    args = parser.parse_args()

    _load_env()
    key = os.environ.get("POLYGON_API_KEY", "")
    if not key:
        print("POLYGON_API_KEY missing", file=sys.stderr)
        return 1

    df = pd.read_excel(args.xlsx, sheet_name="BUY_WATCH")
    meta = pd.read_excel(args.xlsx, sheet_name="Meta")
    signal_date = meta.loc[meta["Key"] == "signal_date", "Value"].iloc[0]

    sleep_s = 1.0 / max(args.rate_limit, 0.5)
    rows = []
    tickers = df["Ticker"].dropna().unique().tolist()
    for i, tk in enumerate(tickers, 1):
        if i > 1:
            time.sleep(sleep_s)
        sub = df[df["Ticker"] == tk].iloc[0]
        live = _live_price(str(tk), key)
        entry = sub.get("Entry")
        t1 = sub.get("Target_1")
        t2 = sub.get("Target_2")
        stop = sub.get("Stop")
        px = live.get("live_price")
        prev = live.get("prev_close")

        upside_t1 = ((t1 - px) / px * 100) if px and pd.notna(t1) else None
        upside_t2 = ((t2 - px) / px * 100) if px and pd.notna(t2) else None
        drift_entry = ((px - entry) / entry * 100) if px and pd.notna(entry) and entry else None
        drift_prev = ((px - prev) / prev * 100) if px and prev else None

        rows.append(
            {
                "ticker": tk,
                "phoenix": sub.get("Phoenix"),
                "fusion": sub.get("Fusion"),
                "pattern": sub.get("Pattern"),
                "chase_risk_sheet": sub.get("Chase_risk"),
                "sheet_entry": entry,
                "sheet_target_1": t1,
                "sheet_target_2": t2,
                "sheet_stop": stop,
                "sheet_hypo_pct_t1": sub.get("Hypothetical_pct_T1"),
                "live_price": px,
                "polygon_prev_close": prev,
                "day_high": live.get("day_high"),
                "day_low": live.get("day_low"),
                "pct_vs_sheet_entry": round(drift_entry, 2) if drift_entry is not None else None,
                "pct_vs_prev_close": round(drift_prev, 2) if drift_prev is not None else None,
                "live_upside_to_t1_pct": round(upside_t1, 2) if upside_t1 is not None else None,
                "live_upside_to_t2_pct": round(upside_t2, 2) if upside_t2 is not None else None,
                "below_stop": px < stop if px and pd.notna(stop) else None,
                "above_target_1": px > t1 if px and pd.notna(t1) else None,
                "phoenix_score": sub.get("Phoenix_score"),
                "fusion_score": sub.get("Fusion_score"),
                "fetch_error": live.get("error"),
                "price_as_of_utc": live.get("as_of"),
            }
        )
        if i % 25 == 0:
            print(f"  … {i}/{len(tickers)}", flush=True)

    out = pd.DataFrame(rows)
    out_path = args.output or ROOT / "data" / "output" / "verify" / f"live_screen_{signal_date}.csv"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(out_path, index=False)

    buy = out[out["phoenix"] == "BUY"].copy()
    ok = buy[
        buy["live_price"].notna()
        & (buy["below_stop"] != True)
        & buy["live_upside_to_t1_pct"].between(5, 10.5)
        & buy["chase_risk_sheet"].isin(["low", "moderate"])
    ].sort_values("phoenix_score", ascending=False)

    print(f"\nSignal date: {signal_date}")
    print(f"Fetched live: {out['live_price'].notna().sum()}/{len(out)} | errors: {out['fetch_error'].notna().sum()}")
    print(f"CSV → {out_path}")
    print(f"\nBUY + live 5-10% to T1 + low/moderate chase: {len(ok)}")
    cols = [
        "ticker", "live_price", "sheet_entry", "pct_vs_sheet_entry",
        "sheet_target_1", "live_upside_to_t1_pct", "sheet_stop", "below_stop",
        "chase_risk_sheet", "phoenix_score", "pattern",
    ]
    if len(ok):
        print(ok[cols].to_string(index=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
