"""Background job runner — wraps existing MyTradingSpace pipelines."""

from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from config import JOBS_DIR, ROOT, UNIVERSE_PATH
from jobs.store import create_job, get_job, update_job
from services.progress_parser import parse_backtest_progress

PYTHON = os.environ.get("MYTRADING_PYTHON") or (
    str(ROOT / ".venv" / "bin" / "python") if (ROOT / ".venv" / "bin" / "python").is_file() else sys.executable
)

DAILY_STEPS = [
    ("spec_validate", "Gate C: spec integrity"),
    ("ops_health", "Gate B: ops health"),
    ("backtest", "Gate D: daily backtest"),
    ("registry_sync", "Gate E: registry sync"),
    ("buy_brief", "Gate F: buy brief"),
    ("chief", "Gate G: chief summary"),
    ("desk_build", "Desk build"),
]

_PROCS: Dict[str, subprocess.Popen] = {}

PARALLEL_PILOT = ROOT / "scripts" / "backtests" / "run_master_data_parallel_pilot.py"


def _log_path(job_id: str) -> Path:
    JOBS_DIR.mkdir(parents=True, exist_ok=True)
    return JOBS_DIR / f"{job_id}.log"


def _append_log(path: Path, text: str) -> None:
    with path.open("a", encoding="utf-8") as f:
        f.write(text)


def _kill_tree(pid: int) -> None:
    try:
        os.killpg(pid, signal.SIGTERM)
    except ProcessLookupError:
        pass
    except Exception:
        try:
            os.kill(pid, signal.SIGTERM)
        except ProcessLookupError:
            pass


def stop_job(job_id: str) -> Optional[Dict[str, Any]]:
    job = get_job(job_id)
    if not job or job["status"] not in ("running", "queued"):
        return job
    proc = _PROCS.pop(job_id, None)
    pid = proc.pid if proc else job.get("pid")
    if pid:
        _kill_tree(int(pid))
    if proc and proc.poll() is None:
        proc.kill()
    now = datetime.now(timezone.utc).isoformat()
    update_job(job_id, status="cancelled", error="Stopped by user", finished_at=now)
    _append_log(Path(job["log_path"]), f"\n[{now}] Stopped by user\n")
    return get_job(job_id)


def _refresh_progress(job_id: str, log: Path) -> None:
    if not log.is_file():
        return
    try:
        text = log.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return
    prog = parse_backtest_progress(text)
    update_job(job_id, progress_json=json.dumps(prog))


def _run_shell(job_id: str, command: str, *, step: str, track_progress: bool = False) -> int:
    log = Path(get_job(job_id)["log_path"])
    update_job(job_id, current_step=step)
    _append_log(log, f"\n==> {step}\n")
    proc = subprocess.Popen(
        ["bash", "-lc", command],
        cwd=str(ROOT),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        env={**os.environ, "PYTHONPATH": str(ROOT), "PYTHONUNBUFFERED": "1"},
        start_new_session=True,
        text=True,
        bufsize=1,
    )
    _PROCS[job_id] = proc
    update_job(job_id, pid=proc.pid)
    assert proc.stdout is not None
    with log.open("a", encoding="utf-8") as lf:
        for line in proc.stdout:
            lf.write(line)
            if track_progress and ("done:" in line.lower() or "sector pilots" in line.lower() or "Tickers:" in line):
                _refresh_progress(job_id, log)
    if track_progress:
        _refresh_progress(job_id, log)
    return proc.wait()


def _start_thread(job_id: str, fn) -> None:
    def wrapper():
        try:
            fn()
            job = get_job(job_id)
            if job and job["status"] == "running":
                update_job(
                    job_id,
                    status="success",
                    current_step="done",
                    finished_at=datetime.now(timezone.utc).isoformat(),
                )
        except Exception as e:
            update_job(job_id, status="failed", error=str(e), finished_at=datetime.now(timezone.utc).isoformat())
            job = get_job(job_id)
            if job:
                _append_log(Path(job["log_path"]), f"\n[error] {e}\n")
        finally:
            _PROCS.pop(job_id, None)

    threading.Thread(target=wrapper, daemon=True).start()


def _parallel_backtest_cmd(date: str, profile: str) -> str:
    merged = ROOT / "data" / "output" / "trading_runs" / f"unified_master_{date}" / "master_pilot.json"
    env_src = f'set -a && [ -f "{ROOT}/.env" ] && source "{ROOT}/.env"; set +a; '
    return env_src + (
        f'"{PYTHON}" -u "{PARALLEL_PILOT}" '
        f'--signal-date "{date}" '
        f'--master-json "{UNIVERSE_PATH}" '
        f'--merged-output "{merged}" '
        f'--backtest-signal-profile "{profile}" '
        f'--sector-jobs 11 --workers 8 --period-workers 2 --cleanup-staging'
    )


def start_daily_ops(date: str, profile: str = "technical_recall") -> Dict[str, Any]:
    job = create_job(
        workflow_id="daily_ops_full",
        title=f"Daily ops {date}",
        params={"date": date, "profile": profile},
        command=f"autonomous_daily + desk build ({date})",
    )
    job_id = job["id"]
    log = Path(job["log_path"])

    def run():
        steps = [
            ("spec_validate", f'python3 "{ROOT}/scripts/spec_validate.py"'),
            ("ops_health", f'"{ROOT}/bin/mts" loop ops --date "{date}" || true'),
            ("backtest", _parallel_backtest_cmd(date, profile)),
            ("registry_sync", f'"{ROOT}/bin/mts" backtest sync'),
            ("buy_brief", f'python3 "{ROOT}/scripts/buy_brief_mobile.py" scan --date "{date}" --write || true'),
            ("chief", f'python3 "{ROOT}/scripts/buy_brief_mobile.py" chief --date "{date}" || true'),
            ("desk_build", f'"{ROOT}/bin/mts" desk build --date "{date}"'),
        ]
        for step_id, cmd in steps:
            job_now = get_job(job_id)
            if job_now and job_now["status"] == "cancelled":
                return
            track = step_id == "backtest"
            code = _run_shell(job_id, cmd, step=step_id, track_progress=track)
            if step_id in ("backtest", "desk_build") and code != 0:
                raise RuntimeError(f"Step {step_id} failed with exit {code}")
        _append_log(log, f"\n==> Done.\n")

    _start_thread(job_id, run)
    return get_job(job_id) or job


def start_unified_backtest(date: str, profile: str = "technical_recall") -> Dict[str, Any]:
    return start_parallel_backtest(date, profile)


def start_parallel_backtest(
    date: str,
    profile: str = "technical_recall",
    *,
    sector_jobs: int = 11,
    workers: int = 8,
) -> Dict[str, Any]:
    merged = ROOT / "data" / "output" / "trading_runs" / f"unified_master_{date}" / "master_pilot.json"
    env_src = f'set -a && [ -f "{ROOT}/.env" ] && source "{ROOT}/.env"; set +a; '
    cmd = env_src + (
        f'"{PYTHON}" -u "{PARALLEL_PILOT}" '
        f'--signal-date "{date}" '
        f'--master-json "{UNIVERSE_PATH}" '
        f'--merged-output "{merged}" '
        f'--backtest-signal-profile "{profile}" '
        f'--sector-jobs {sector_jobs} --workers {workers} --period-workers 2 --cleanup-staging'
    )
    job = create_job(
        workflow_id="parallel_backtest",
        title=f"Parallel backtest {date}",
        params={"date": date, "profile": profile, "sector_jobs": sector_jobs, "workers": workers},
        command=cmd,
    )
    job_id = job["id"]
    log = Path(job["log_path"])

    def run():
        code = _run_shell(job_id, cmd, step="backtest", track_progress=True)
        if code != 0:
            raise RuntimeError(f"Backtest failed exit {code}")
        _run_shell(job_id, f'"{ROOT}/bin/mts" backtest sync', step="registry_sync")

    _start_thread(job_id, run)
    return get_job(job_id) or job


def start_sector_backtest(date: str, sector: str, profile: str = "technical_recall") -> Dict[str, Any]:
    env_src = f'set -a && [ -f "{ROOT}/.env" ] && source "{ROOT}/.env"; set +a; '
    cmd = env_src + (
        f'"{ROOT / "bin" / "mts"}" sector --sector "{sector}" --date "{date}" '
        f'--backtest-signal-profile "{profile}" --full-sector'
    )
    job = create_job(
        workflow_id="sector_backtest",
        title=f"Sector backtest {sector} · {date}",
        params={"date": date, "sector": sector, "profile": profile},
        command=cmd,
    )
    job_id = job["id"]
    log = Path(job["log_path"])

    def run():
        code = _run_shell(job_id, cmd, step="backtest", track_progress=True)
        if code != 0:
            raise RuntimeError(f"Sector backtest failed exit {code}")
        _run_shell(job_id, f'"{ROOT}/bin/mts" backtest sync', step="registry_sync")

    _start_thread(job_id, run)
    return get_job(job_id) or job


def list_daily_steps() -> List[Dict[str, str]]:
    return [{"id": s[0], "label": s[1]} for s in DAILY_STEPS]
