"""SQLite-backed job store for Siraj 2.0."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional
from uuid import uuid4

from config import JOBS_DIR


def _db_path() -> Path:
    JOBS_DIR.mkdir(parents=True, exist_ok=True)
    return JOBS_DIR / "jobs.sqlite"


def _conn() -> sqlite3.Connection:
    c = sqlite3.connect(_db_path())
    c.row_factory = sqlite3.Row
    return c


def init_db() -> None:
    with _conn() as c:
        c.execute(
            """
            CREATE TABLE IF NOT EXISTS jobs (
                id TEXT PRIMARY KEY,
                workflow_id TEXT NOT NULL,
                title TEXT NOT NULL,
                status TEXT NOT NULL,
                current_step TEXT,
                params TEXT,
                command TEXT,
                pid INTEGER,
                log_path TEXT,
                progress_json TEXT,
                error TEXT,
                started_at TEXT,
                finished_at TEXT
            )
            """
        )
        cols = {row[1] for row in c.execute("PRAGMA table_info(jobs)").fetchall()}
        if "progress_json" not in cols:
            c.execute("ALTER TABLE jobs ADD COLUMN progress_json TEXT")


def create_job(
    *,
    workflow_id: str,
    title: str,
    params: Dict[str, Any],
    command: str,
    log_path: Optional[str] = None,
) -> Dict[str, Any]:
    job_id = uuid4().hex[:12]
    if not log_path:
        JOBS_DIR.mkdir(parents=True, exist_ok=True)
        log_path = str(JOBS_DIR / f"{job_id}.log")
    now = datetime.now(timezone.utc).isoformat()
    with _conn() as c:
        c.execute(
            """
            INSERT INTO jobs (id, workflow_id, title, status, current_step, params, command, log_path, started_at)
            VALUES (?, ?, ?, 'running', 'starting', ?, ?, ?, ?)
            """,
            (job_id, workflow_id, title, json.dumps(params), command, log_path, now),
        )
    return get_job(job_id) or {}


def update_job(job_id: str, **fields: Any) -> None:
    allowed = {"status", "current_step", "pid", "error", "finished_at", "progress_json"}
    parts = []
    vals: List[Any] = []
    for k, v in fields.items():
        if k not in allowed:
            continue
        parts.append(f"{k} = ?")
        vals.append(v)
    if not parts:
        return
    vals.append(job_id)
    with _conn() as c:
        c.execute(f"UPDATE jobs SET {', '.join(parts)} WHERE id = ?", vals)


def get_job(job_id: str) -> Optional[Dict[str, Any]]:
    with _conn() as c:
        row = c.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
    if not row:
        return None
    job = dict(row)
    job["params"] = json.loads(job.get("params") or "{}")
    try:
        job["progress"] = json.loads(job.get("progress_json") or "{}")
    except json.JSONDecodeError:
        job["progress"] = {}
    log_path = job.get("log_path")
    if log_path and Path(log_path).is_file():
        data = Path(log_path).read_bytes()
        job["log_tail"] = data[-12000:].decode("utf-8", errors="replace")
    else:
        job["log_tail"] = ""
    return job


def list_jobs(limit: int = 30) -> List[Dict[str, Any]]:
    with _conn() as c:
        rows = c.execute(
            "SELECT * FROM jobs ORDER BY started_at DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return [get_job(r["id"]) for r in rows if r["id"]]
