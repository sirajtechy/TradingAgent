"""Siraj 2.0 — FastAPI backend for MyTradingSpace."""

from __future__ import annotations

import sys
from pathlib import Path

API_ROOT = Path(__file__).resolve().parent
REPO_ROOT = API_ROOT.parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
if str(API_ROOT) not in sys.path:
    sys.path.insert(0, str(API_ROOT))

from typing import List, Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from config import API_PORT, UI_ORIGIN
from jobs.runner import (
    list_daily_steps,
    start_daily_ops,
    start_parallel_backtest,
    start_sector_backtest,
    start_unified_backtest,
    stop_job,
)
from jobs.store import get_job, init_db, list_jobs
from services.backtest_engine import BACKTEST_PROFILES, compare_runs, drilldown, get_run, labeling_status, list_runs
from services.confusion_lab import full_confusion_report, latest_labeled_date, slice_with_thresholds
from services.platform import get_analyze, get_chief_brief, get_desk_bundle, get_today_bundle, load_universe

app = FastAPI(title="Siraj 2.0 API", version="2.0.0", docs_url="/docs")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[UI_ORIGIN, "http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:3060"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup() -> None:
    try:
        from dotenv import load_dotenv

        load_dotenv(REPO_ROOT / ".env")
    except ImportError:
        pass
    init_db()


@app.get("/api/v1/health")
def health():
    return {"ok": True, "service": "siraj-api", "version": "2.0.0"}


@app.get("/api/v1/today")
def today(date: Optional[str] = Query(None)):
    bundle = get_today_bundle(date)
    sig = bundle.get("signal_date") or date
    if sig:
        bundle["labeling"] = labeling_status(str(sig))
    return bundle


@app.get("/api/v1/universe")
def universe():
    return load_universe()


@app.get("/api/v1/signals")
def signals(date: Optional[str] = Query(None)):
    from pipelines.desk import build_candidates

    sig = date or __import__("datetime").date.today().isoformat()
    return build_candidates(sig)


@app.get("/api/v1/chief")
def chief(date: Optional[str] = Query(None)):
    return get_chief_brief(date)


@app.get("/api/v1/desk")
def desk(date: Optional[str] = Query(None)):
    return get_desk_bundle(date)


@app.get("/api/v1/analyze/{ticker}")
def analyze(ticker: str, date: Optional[str] = Query(None), fusion: str = Query("full")):
    return get_analyze(ticker, date, fusion)


@app.get("/api/v1/backtest/profiles")
def backtest_profiles():
    return {"profiles": BACKTEST_PROFILES}


@app.get("/api/v1/backtest/labeling")
def backtest_labeling(date: str = Query(...)):
    return labeling_status(date)


@app.get("/api/v1/backtest/latest-labeled")
def backtest_latest_labeled():
    d = latest_labeled_date()
    status = labeling_status(d) if d else {"ok": False}
    return {"date": d, "ok": bool(d), "labeling": status}


@app.get("/api/v1/backtest/runs")
def backtest_runs(
    limit: int = Query(50, le=200),
    signal_date: Optional[str] = Query(None),
    sector: Optional[str] = Query(None),
    profile: Optional[str] = Query(None),
):
    return list_runs(limit=limit, signal_date=signal_date, sector=sector, profile=profile)


@app.get("/api/v1/backtest/runs/{run_key}")
def backtest_run_detail(run_key: str):
    doc = get_run(run_key)
    if not doc.get("ok"):
        raise HTTPException(404, doc.get("error", "Not found"))
    return doc


@app.get("/api/v1/backtest/runs/{run_key}/drilldown")
def backtest_run_drilldown(
    run_key: str,
    agent: str = Query("phoenix"),
    bucket: str = Query("FP"),
    limit: int = Query(200, le=500),
):
    return drilldown(run_key, agent=agent, bucket=bucket, limit=limit)


@app.get("/api/v1/backtest/compare")
def backtest_compare(run_keys: str = Query(..., description="Comma-separated run keys")):
    keys = [k.strip() for k in run_keys.split(",") if k.strip()]
    return compare_runs(keys)


@app.get("/api/v1/backtest/confusion")
def backtest_confusion(date: str = Query(...)):
    return full_confusion_report(date)


class SliceRequest(BaseModel):
    date: str
    min_score: float = Field(75.0, ge=0, le=100)
    include_watch: bool = False


@app.post("/api/v1/backtest/confusion/slice")
def backtest_slice(body: SliceRequest):
    return slice_with_thresholds(body.date, min_score=body.min_score, include_watch=body.include_watch)


class DailyOpsRequest(BaseModel):
    date: str
    profile: str = "technical_recall"


class BacktestJobRequest(BaseModel):
    date: str
    profile: str = "technical_recall"
    sector_jobs: int = Field(11, ge=1, le=20)
    workers: int = Field(8, ge=1, le=16)


class SectorBacktestRequest(BaseModel):
    date: str
    sector: str
    profile: str = "technical_recall"


@app.get("/api/v1/ops/steps")
def ops_steps():
    return {"steps": list_daily_steps()}


@app.get("/api/v1/jobs")
def jobs_list():
    return {"jobs": list_jobs()}


@app.get("/api/v1/jobs/{job_id}")
def jobs_get(job_id: str):
    job = get_job(job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    return {"job": job}


@app.post("/api/v1/jobs/daily")
def jobs_daily(body: DailyOpsRequest):
    job = start_daily_ops(body.date, body.profile)
    return {"ok": True, "job": job}


@app.post("/api/v1/jobs/backtest/unified")
def jobs_backtest(body: BacktestJobRequest):
    job = start_parallel_backtest(body.date, body.profile, sector_jobs=body.sector_jobs, workers=body.workers)
    return {"ok": True, "job": job}


@app.post("/api/v1/jobs/backtest/sector")
def jobs_backtest_sector(body: SectorBacktestRequest):
    job = start_sector_backtest(body.date, body.sector, body.profile)
    return {"ok": True, "job": job}


@app.post("/api/v1/jobs/{job_id}/stop")
def jobs_stop(job_id: str):
    job = stop_job(job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    return {"ok": True, "job": job}


@app.get("/api/v1/registry/runs")
def registry_runs(limit: int = Query(20, le=100)):
    return list_runs(limit=limit)


@app.post("/api/v1/registry/sync")
def registry_sync():
    import subprocess
    from config import ROOT

    proc = subprocess.run(
        [str(ROOT / "bin" / "mts"), "backtest", "sync"],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
    )
    return {"ok": proc.returncode == 0, "stdout": proc.stdout[-2000:], "stderr": proc.stderr[-1000:]}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=API_PORT, reload=False)
