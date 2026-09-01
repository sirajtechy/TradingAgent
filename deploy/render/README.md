# Deploying MyTradingSpace to Render.com

Goal: the Research Lab dashboard (`/research/*`, incl. the new `/research/pnl`) reachable from any
device, with the daily backtest + trade-simulation pipelines running on a schedule and writing to the
same storage the dashboard reads. Nothing here places orders — it is the same read-only research
surface, hosted.

## 1. Shape of the deployment

```
                ┌──────────────────────────────── Render Web Service (Docker) ───────────────────────────────┐
  browser ───►  │  next start :3055  (apps/backtest-dashboard)                                              │
                │      reads  /app/data/output/trading_runs/**  (master_pilot.json, pnl/trade_outcomes_*)   │
                │      /api/analyze spawns  python -m pipelines analyze  (same container, same env)         │
                │  supercronic (MTS_SCHEDULE=1)                                                              │
                │      22:30 UTC Mon–Fri  ./bin/mts daily --no-telegram                                      │
                │      23:15 UTC Mon–Fri  ./bin/mts pnl --lookback-days 60                                   │
                └──────────────────┬────────────────────────────────────────────────────────────────────────┘
                                   │ persistent disk  mts-output  →  /app/data/output   (5 GB)
                                   ▼
                        Polygon / FRED / FMP / Finnhub / SEC EDGAR (outbound HTTPS)
```

Why one service instead of Web Service + Cron Job: Render persistent disks attach to **exactly one
service**, and the dashboard is filesystem-driven (`getMyTradingSpaceRoot()` → `data/output/...`).
A separate Cron Job would write to its own ephemeral disk and the dashboard would never see the
artifacts. Running the schedule inside the web container (supercronic) keeps a single source of truth
and no object-storage plumbing. If you later want isolation, Phase 2 below moves artifacts to S3/R2.

Files added for this:

| File | Role |
|------|------|
| `render.yaml` | Render Blueprint: Docker web service, disk mount, env var keys (values are set in the UI) |
| `deploy/render/Dockerfile` | Multi-stage: `next build` in a Node stage → Python 3.11 runtime + Node 20 + supercronic |
| `deploy/render/start.sh` | Entrypoint: optional supercronic, then `next start -p $PORT` |
| `deploy/render/crontab` | Daily backtest + P&L replay schedule (UTC) |
| `deploy/render/requirements-render.txt` | Python runtime deps (pyproject deps + openpyxl/pyyaml) |

## 2. Prerequisites

- Render account with a payment method (persistent disks require a paid instance; `starter` is fine).
- GitHub repo `sirajtechy/TradingAgent` connected to Render (Render → Account → GitHub).
- API keys: `POLYGON_API_KEY` (required for backtests + `pnl`), `FRED_API_KEY`, optional
  `FMP_API_KEY`, `FINNHUB_API_KEY`, `SEC_EDGAR_USER_AGENT`, `TELEGRAM_BOT_TOKEN`/`TELEGRAM_CHAT_ID`.

## 3. Step-by-step

1. **Merge this branch** (or point Render at it) so `render.yaml` + `deploy/render/` exist on the branch you deploy.
2. Render dashboard → **Blueprints → New Blueprint Instance** → pick the repo/branch → Render reads `render.yaml`.
3. In the prompt for `sync: false` env vars, paste the real keys (they are stored encrypted in Render; never in git).
4. Click **Apply**. First build takes ~6–10 min (npm ci + next build + pip install).
5. When the service shows *Live*, open `https://<service>.onrender.com/research`.
6. Seed data (choose one):
   - wait for the 22:30 UTC cron to run `./bin/mts daily`, or
   - open **Shell** on the service and run manually:
     ```bash
     ./bin/mts unified --date 2026-08-29          # one backtest run → master_pilot.json
     ./bin/mts pnl --from 2026-06-01 --to 2026-08-15   # replay BUY signals → /research/pnl
     ```
   - or upload existing local artifacts: `data/output/trading_runs/**` via the Shell + `curl`/`scp` alternative (Render Shell supports paste; for bulk use Phase 2 object storage).
7. Verify the smoke checklist in §5.

## 4. Configuration reference

| Env var | Required | Notes |
|---------|----------|-------|
| `PORT` | yes | Render injects; `render.yaml` pins 3055 to match `./bin/mts` docs |
| `MTS_SCHEDULE` | no (`1`) | `0` disables in-container cron (dashboard only) |
| `POLYGON_API_KEY` | yes for pipelines | Dashboard renders existing artifacts without it |
| `FRED_API_KEY` | recommended | Macro agent; falls back to yfinance |
| `FMP_API_KEY`, `FINNHUB_API_KEY` | optional | News/insider/geo enrichment |
| `SEC_EDGAR_USER_AGENT` | recommended | SEC requires contact info for Form 4 pulls |
| `TELEGRAM_*` | optional | Cron uses `--no-telegram`; remove the flag in `deploy/render/crontab` to notify |
| `TZ` | `UTC` | Cron lines are written in UTC |

Instance sizing: `starter` (512 MB) runs the dashboard comfortably. `./bin/mts daily` over the full
universe is CPU/network bound; if the cron gets OOM-killed, move to `standard` (2 GB) or reduce
`--workers`. The disk holds every run bundle — 5 GB ≈ years of daily runs at the current ~2 MB/run.

## 5. Post-deploy smoke checklist

```bash
BASE=https://<service>.onrender.com
curl -fsS $BASE/research               >/dev/null && echo hub ok
curl -fsS $BASE/api/research/pnl | python3 -m json.tool | head -20   # ok:true or the "run ./bin/mts pnl" hint
curl -fsS "$BASE/api/research/pnl?file=../../etc/passwd" | head -c 200  # must NOT read outside pnl/
```

In the browser: `/research/phoenix`, `/research/runs`, `/research/signals`, `/research/pnl`
(verdict banner, KPI cards, equity curve, breakdown tables, report selector), `/research/analyze?ticker=AAPL`
(exercises the Python spawn path inside the container).

Cron verification: Render → service → **Logs**, look for `[start] supercronic` and the job lines; or
`tail data/output/logs/cron-*.log` from the Shell tab.

## 6. Security notes

- All keys are Render env vars (`sync: false`) — never committed, never sent to the browser (all API
  routes run server-side).
- The dashboard has no auth. Before sharing the URL, either put it behind Render **Access Control**
  (IP allowlist / password on paid plans) or front it with Cloudflare Access. The data is research
  output, but the `/api/analyze` route does spend Polygon/FMP quota on demand.
- `/api/research/pnl?file=` only accepts `trade_outcomes_*.json` basenames inside `data/output/trading_runs/pnl/`.

## 7. Phase 2 (optional): decoupled pipelines + object storage

When runs get heavier or you want the dashboard to never compete with a backtest for CPU:

1. Add a Render **Cron Job** service (same Dockerfile, `startCommand: ./bin/mts daily && ./bin/mts pnl --lookback-days 60`).
2. Sync `data/output/trading_runs/` to Cloudflare R2 / S3 after each run (`aws s3 sync`, or a small
   `pipelines/publish.py`), and have the web service pull on start + every N minutes.
3. Set `MTS_SCHEDULE=0` on the web service and drop its disk.

## 8. Local rehearsal (what CI/dev should run before deploying)

```bash
docker build -f deploy/render/Dockerfile -t mts-render .
docker run --rm -p 3055:3055 -e MTS_SCHEDULE=0 -v "$PWD/data/output:/app/data/output" mts-render
# → http://localhost:3055/research/pnl
```
