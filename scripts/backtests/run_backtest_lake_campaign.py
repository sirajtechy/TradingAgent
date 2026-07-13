#!/usr/bin/env python3
"""
Monthly backtest campaign — technical-only (Phoenix + all strategy agents),
full halal universe, copies every completed run into the permanent
data/backtest_lake/runs/ corpus as it finishes.

Scoped to any date range via --start-date/--end-date (defaults to the full
2024-01-01..2025-12-31 sweep). N signal dates per calendar month, evenly
spread across the month and shifted back to the nearest weekday if needed —
N is --dates-per-month (default 2: the 1st and 15th). Each date is a fresh
run_master_data_parallel_pilot.py invocation against the current halal
universe, eval_days=18 (middle of the requested 15-20 day horizon).

Examples
--------
Full default sweep (48 dates, 2024-2025):
    python scripts/backtests/run_backtest_lake_campaign.py

Just Q1 2025, 2 dates/month (6 dates):
    python scripts/backtests/run_backtest_lake_campaign.py \\
        --start-date 2025-01-01 --end-date 2025-03-31

One month, 3 dates (2025-02-01/10/20):
    python scripts/backtests/run_backtest_lake_campaign.py \\
        --start-date 2025-02-01 --end-date 2025-02-28 --dates-per-month 3

Resilient: a failed date is logged and skipped, not fatal to the campaign.
Idempotent: a date already present in the lake is skipped on re-run unless
--force is passed, so this script is safe to re-invoke after an interruption.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
PILOT = ROOT / "scripts" / "backtests" / "run_master_data_parallel_pilot.py"
LAKE_RUNS = ROOT / "data" / "backtest_lake" / "runs"
STAGING_ROOT = ROOT / "data" / "output" / "_staging_backtest_lake"

EVAL_DAYS = 18
BACKTEST_SIGNAL_PROFILE = "technical_recall"
DEFAULT_START = date(2024, 1, 1)
DEFAULT_END = date(2025, 12, 31)


def _nearest_prior_weekday(d: date) -> date:
    while d.weekday() >= 5:  # Sat=5, Sun=6
        d -= timedelta(days=1)
    return d


def _month_range(start: date, end: date) -> list[tuple[int, int]]:
    """Inclusive list of (year, month) from start's month to end's month."""
    months: list[tuple[int, int]] = []
    y, m = start.year, start.month
    while (y, m) <= (end.year, end.month):
        months.append((y, m))
        m += 1
        if m > 12:
            m = 1
            y += 1
    return months


def generate_dates(
    start_date: date = DEFAULT_START,
    end_date: date = DEFAULT_END,
    *,
    dates_per_month: int = 2,
) -> list[str]:
    """
    N evenly-spread signal dates per calendar month between start_date and
    end_date (inclusive months) — days chosen as roughly day 1, 15, and (for
    N=3) day 22, shifted back to the nearest weekday. Dates outside
    [start_date, end_date] within a boundary month are still generated (the
    whole month is swept) — pass exact month boundaries to avoid that.
    """
    if dates_per_month < 1:
        raise ValueError("dates_per_month must be >= 1")
    day_slots = {1: [1], 2: [1, 15], 3: [1, 10, 20]}.get(
        dates_per_month, [1 + i * (28 // dates_per_month) for i in range(dates_per_month)]
    )

    dates: list[str] = []
    for year, month in _month_range(start_date, end_date):
        for day in day_slots:
            target = date(year, month, day)
            # Day 1 shifts FORWARD on a weekend — shifting backward would
            # cross into the previous month, defeating an explicit
            # single-month request (e.g. "just February" landing on
            # January 31st because Feb 1 was a Saturday).
            if day == 1 and target.weekday() >= 5:
                d = target + timedelta(days=(7 - target.weekday()))
            else:
                d = _nearest_prior_weekday(target)
            dates.append(d.isoformat())
    return dates


def run_one_date(signal_date: str, *, force: bool) -> dict:
    lake_dir = LAKE_RUNS / f"unified_master_{signal_date}"
    lake_path = lake_dir / "master_pilot.json"
    if lake_path.is_file() and not force:
        return {"signal_date": signal_date, "status": "skipped_existing"}

    # Everything lives under this campaign's own staging root — never write
    # into data/output/trading_runs/, which the live Trading Desk reads as
    # "today's run". A prior version of this script wrote merged_output
    # there directly and left 12 dates of 2024 backtest data behind, which
    # made the desk pick a 2024 date as the "latest" signal date.
    staging_dir = STAGING_ROOT / f"_staging_unified_master_{signal_date}"
    merged_output = STAGING_ROOT / f"unified_master_{signal_date}" / "master_pilot.json"

    cmd = [
        sys.executable,
        str(PILOT),
        "--signal-date", signal_date,
        "--eval-days", str(EVAL_DAYS),
        "--output-root", str(staging_dir),
        "--merged-output", str(merged_output),
        "--backtest-signal-profile", BACKTEST_SIGNAL_PROFILE,
        "--cleanup-staging",
    ]
    r = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True)
    if r.returncode != 0:
        return {
            "signal_date": signal_date,
            "status": "failed",
            "stderr_tail": (r.stderr or "")[-2000:],
        }

    if not merged_output.is_file():
        return {"signal_date": signal_date, "status": "failed", "stderr_tail": "no merged output produced"}

    lake_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(merged_output, lake_path)
    shutil.rmtree(merged_output.parent, ignore_errors=True)  # clean up the staging copy
    return {"signal_date": signal_date, "status": "ok", "lake_path": str(lake_path)}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--start-date", type=date.fromisoformat, default=None, metavar="YYYY-MM-DD",
        help="First month to sweep (default 2024-01-01)",
    )
    ap.add_argument(
        "--end-date", type=date.fromisoformat, default=None, metavar="YYYY-MM-DD",
        help="Last month to sweep, inclusive (default 2025-12-31)",
    )
    ap.add_argument(
        "--dates-per-month", type=int, default=2,
        help="Signal dates per calendar month (1, 2, or 3 — default 2: the 1st and 15th)",
    )
    ap.add_argument(
        "--start-year", type=int, default=None,
        help="Deprecated — use --start-date. Kept for backward compatibility.",
    )
    ap.add_argument(
        "--end-year", type=int, default=None,
        help="Deprecated — use --end-date. Kept for backward compatibility.",
    )
    ap.add_argument("--force", action="store_true", help="Re-run dates already present in the lake")
    args = ap.parse_args()

    start = args.start_date or (date(args.start_year, 1, 1) if args.start_year else DEFAULT_START)
    end = args.end_date or (date(args.end_year, 12, 31) if args.end_year else DEFAULT_END)

    dates = generate_dates(start, end, dates_per_month=args.dates_per_month)
    print(
        f"Campaign: {len(dates)} dates ({start.isoformat()} .. {end.isoformat()}, "
        f"{args.dates_per_month}/month), eval_days={EVAL_DAYS}, profile={BACKTEST_SIGNAL_PROFILE}",
        flush=True,
    )

    results = []
    for i, d in enumerate(dates, 1):
        print(f"[{i}/{len(dates)}] {d} ...", flush=True)
        res = run_one_date(d, force=args.force)
        results.append(res)
        print(f"[{i}/{len(dates)}] {d} -> {res['status']}", flush=True)
        if res["status"] == "failed":
            print(f"    {res.get('stderr_tail', '')[-400:]}", file=sys.stderr, flush=True)

    ok = sum(1 for r in results if r["status"] == "ok")
    skipped = sum(1 for r in results if r["status"] == "skipped_existing")
    failed = sum(1 for r in results if r["status"] == "failed")
    print(f"\nDone. ok={ok} skipped={skipped} failed={failed} total={len(results)}", flush=True)

    summary_path = LAKE_RUNS.parent / f"campaign_summary_{date.today().isoformat()}.json"
    summary_path.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"Summary -> {summary_path}", flush=True)

    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
