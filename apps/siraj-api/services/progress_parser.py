"""Parse backtest job logs into structured progress for UI."""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional

_SECTOR_TOTAL = re.compile(r"Running (\d+) sector pilots", re.I)
_SECTOR_DONE = re.compile(r"^\s*done:\s*(.+)$", re.I | re.M)
_TICKERS_MERGED = re.compile(r"Tickers:\s*(\d+)", re.I)
_REGISTRY = re.compile(r"Registry ingested", re.I)
_MERGED_PATH = re.compile(r"Merged master_pilot\.json", re.I)


def parse_backtest_progress(log_text: str) -> Dict[str, Any]:
    text = log_text or ""
    total_sectors: Optional[int] = None
    m = _SECTOR_TOTAL.search(text)
    if m:
        total_sectors = int(m.group(1))
    done_sectors: List[str] = [s.strip() for s in _SECTOR_DONE.findall(text)]
    tickers_done: Optional[int] = None
    tm = _TICKERS_MERGED.search(text)
    if tm:
        tickers_done = int(tm.group(1))

    sector_pct: Optional[float] = None
    if total_sectors and total_sectors > 0:
        sector_pct = round(min(100.0, 100.0 * len(done_sectors) / total_sectors), 1)

    phase = "starting"
    if _REGISTRY.search(text):
        phase = "registry_sync"
    elif _MERGED_PATH.search(text) or tickers_done:
        phase = "merging"
    elif done_sectors or total_sectors:
        phase = "sector_pilots"

    events: List[Dict[str, str]] = []
    for sec in done_sectors[-20:]:
        events.append({"type": "sector_done", "label": sec})

    return {
        "phase": phase,
        "total_sectors": total_sectors,
        "sectors_done": len(done_sectors),
        "sector_names_done": done_sectors,
        "sector_pct": sector_pct,
        "tickers_merged": tickers_done,
        "events": events,
    }
