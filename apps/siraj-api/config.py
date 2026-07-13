"""Siraj 2.0 API configuration."""

from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
API_PORT = int(os.environ.get("SIRAJ_API_PORT", "8000"))
UI_ORIGIN = os.environ.get("SIRAJ_UI_ORIGIN", "http://localhost:5173")
JOBS_DIR = ROOT / "data" / "output" / ".mts" / "siraj_jobs"
UNIVERSE_PATH = ROOT / "data" / "input" / "master_data" / "halal_sector_full_universe.json"
TRADING_RUNS = ROOT / "data" / "output" / "trading_runs"
RESEARCH_DIR = ROOT / "data" / "output" / "research"
DESK_DIR = ROOT / "data" / "output" / "desk"
