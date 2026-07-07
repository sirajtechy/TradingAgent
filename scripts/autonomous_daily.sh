#!/usr/bin/env bash
# Autonomous daily research ops — backtest, sync, export (human reviews dashboard).
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

DATE="${1:-$(python3 -c 'from datetime import date; print(date.today().isoformat())')}"

echo "==> MyTradingSpace autonomous daily — signal_date=${DATE}"

if [[ -f .env ]]; then
  set -a
  # shellcheck disable=SC1091
  source .env 2>/dev/null || true
  set +a
fi

echo "==> Gate C: spec integrity"
python3 scripts/spec_validate.py

echo "==> Gate B: research ops health (optional)"
./bin/mts loop ops --date "${DATE}" || true

RUN_DIR="data/output/trading_runs/unified_master_${DATE}"
MASTER_JSON="${RUN_DIR}/master_pilot.json"

echo "==> Gate D: daily backtest"
./bin/mts daily --date "${DATE}" 2>/dev/null || \
python3 scripts/backtests/run_master_data_parallel_pilot.py \
  --signal-date "${DATE}" \
  --master-json data/input/master_data/halal_sector_full_universe.json \
  --merged-output "${MASTER_JSON}" \
  --backtest-signal-profile technical_recall \
  --sector-jobs 11 --workers 8 --period-workers 2 --cleanup-staging

echo "==> Gate E: registry sync + eligible export"
./bin/mts backtest sync
if [[ -f "${MASTER_JSON}" ]]; then
  python3 scripts/dashboard/export_eligible_backtest.py --run "${MASTER_JSON}" || true
fi

echo "==> Gate F: buy brief scan (fast index for Chief of Staff)"
python3 scripts/buy_brief_mobile.py scan --date "${DATE}" --write || true

echo "==> Gate G: chief of staff summary"
python3 scripts/buy_brief_mobile.py chief --date "${DATE}" || true

echo "==> Done. Start dashboard: ./bin/mts dashboard -b"
echo "    Run: ${MASTER_JSON}"
