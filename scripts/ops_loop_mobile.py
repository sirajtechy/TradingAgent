#!/usr/bin/env python3
"""Mobile/OpenClaw JSON API for ops loop — status, run, logs."""

from __future__ import annotations

import json
import subprocess
import sys
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _run(cmd: list[str], *, cwd: Path | None = None, timeout: int | None = None) -> tuple[int, str]:
    proc = subprocess.run(
        cmd,
        cwd=cwd or ROOT,
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    out = (proc.stdout or "") + (proc.stderr or "")
    return proc.returncode, out


def cmd_status() -> dict:
    gui = f"gui/{subprocess.check_output(['id', '-u'], text=True).strip()}"
    label = "com.mts.ops-loop"
    installed = False
    try:
        proc = subprocess.run(
            ["launchctl", "print", f"{gui}/{label}"],
            capture_output=True,
            text=True,
        )
        installed = proc.returncode == 0
    except OSError:
        pass

    log_dir = ROOT / "data" / "output" / "logs" / "ops-loop"
    latest_link = log_dir / "latest.log"
    log_path = ""
    log_tail = ""
    if latest_link.is_file() or latest_link.is_symlink():
        try:
            resolved = latest_link.resolve()
            log_path = str(resolved.relative_to(ROOT))
            text = resolved.read_text(encoding="utf-8", errors="replace")
            log_tail = text[-2500:]
        except OSError:
            pass

    signal_date = date.today().isoformat()
    master = ROOT / "data" / "output" / "trading_runs" / f"unified_master_{signal_date}" / "master_pilot.json"

    gw_ok = False
    gw_detail = ""
    try:
        code, out = _run(["openclaw", "gateway", "status"])
        gw_ok = code == 0 and "running" in out.lower()
        gw_detail = out.strip()[-500:]
    except OSError:
        gw_detail = "openclaw CLI not in PATH"

    return {
        "ok": True,
        "command": "status",
        "schedule": {
            "installed": installed,
            "label": label,
            "when": "Mon-Fri 02:00 local",
        },
        "gateway": {
            "running": gw_ok,
            "detail_tail": gw_detail,
        },
        "last_run": {
            "log_path": log_path,
            "tail": log_tail,
        },
        "today": {
            "signal_date": signal_date,
            "master_pilot": str(master.relative_to(ROOT)) if master.is_file() else None,
            "exists": master.is_file(),
        },
    }


def cmd_run(signal_date: str | None = None) -> dict:
    script = ROOT / "scripts" / "ops_loop_scheduled.sh"
    if signal_date:
        script = ROOT / "scripts" / "autonomous_daily.sh"
        cmd = ["bash", str(script), signal_date]
    else:
        cmd = ["bash", str(script)]

    try:
        code, out = _run(cmd, timeout=3600)
    except subprocess.TimeoutExpired:
        return {"ok": False, "command": "run", "error": "timeout after 3600s", "signal_date": signal_date}

    return {
        "ok": code == 0,
        "command": "run",
        "signal_date": signal_date or date.today().isoformat(),
        "exit_code": code,
        "log_tail": out[-4000:],
    }


def cmd_log() -> dict:
    log_dir = ROOT / "data" / "output" / "logs" / "ops-loop"
    latest = log_dir / "latest.log"
    if not latest.exists():
        return {"ok": False, "command": "log", "error": "no ops loop log yet"}
    text = latest.read_text(encoding="utf-8", errors="replace")
    return {
        "ok": True,
        "command": "log",
        "log_path": str(latest.resolve().relative_to(ROOT)),
        "body": text[-8000:],
    }


def main() -> int:
    if len(sys.argv) < 2:
        print(json.dumps({"ok": False, "error": "usage: status|run|run-date YYYY-MM-DD|log"}))
        return 1

    action = sys.argv[1].lower()
    if action == "status":
        result = cmd_status()
    elif action == "run":
        result = cmd_run()
    elif action == "run-date":
        if len(sys.argv) < 3:
            print(json.dumps({"ok": False, "error": "run-date requires YYYY-MM-DD"}))
            return 1
        result = cmd_run(sys.argv[2])
    elif action == "log":
        result = cmd_log()
    else:
        print(json.dumps({"ok": False, "error": f"unknown action: {action}"}))
        return 1

    print(json.dumps(result, indent=2))
    return 0 if result.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
