#!/usr/bin/env bash
# Container entrypoint for Render: Research Lab dashboard + (optional) in-container schedules.
#
#   MTS_SCHEDULE=1      also run deploy/render/crontab via supercronic (daily backtest + pnl)
#   PORT                Render injects this; defaults to 3055
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/../.."

PORT="${PORT:-3055}"
mkdir -p data/output/trading_runs data/output/logs

if [[ "${MTS_SCHEDULE:-0}" == "1" ]]; then
  echo "[start] supercronic: deploy/render/crontab"
  supercronic -passthrough-logs deploy/render/crontab &
fi

echo "[start] Research Lab on :${PORT}"
cd apps/backtest-dashboard
exec npx next start -p "${PORT}"
