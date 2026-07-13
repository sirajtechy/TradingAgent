#!/usr/bin/env python3
"""
Poll IB Gateway every N seconds (default 60) for live portfolio positions and
write the snapshot to data/output/desk/ib_live_positions.json.

Read-only, always: every connection uses readonly=True, and no order-related
IB API call appears anywhere in this file or in pipelines/ib_positions.py.

Usage:
    .venv/bin/python scripts/ib_positions_poller.py
    .venv/bin/python scripts/ib_positions_poller.py --interval 30
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from pipelines.ib_positions import write_ib_positions_snapshot  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--interval", type=float, default=60.0, help="Seconds between polls (default 60)")
    ap.add_argument("--once", action="store_true", help="Fetch a single snapshot and exit")
    args = ap.parse_args()

    print(
        f"IB positions poller starting — read-only, every {args.interval:.0f}s. Ctrl-C to stop.",
        flush=True,
    )
    while True:
        payload = write_ib_positions_snapshot()
        if payload.get("ok"):
            n = len(payload.get("positions") or [])
            print(f"[{payload['as_of']}] wrote {n} position(s) -> {payload.get('output_path')}", flush=True)
        else:
            print(f"[poll failed] {payload.get('error')}", file=sys.stderr, flush=True)

        if args.once:
            return 0 if payload.get("ok") else 1

        try:
            time.sleep(args.interval)
        except KeyboardInterrupt:
            print("\nStopped.")
            return 0


if __name__ == "__main__":
    raise SystemExit(main())
