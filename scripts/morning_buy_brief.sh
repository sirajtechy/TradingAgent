#!/usr/bin/env bash
# Morning buy brief — scan + fusion top picks after overnight ops (Mon–Fri).
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

LOG_DIR="${ROOT}/data/output/logs/buy-brief"
mkdir -p "${LOG_DIR}"
STAMP="$(date +%Y-%m-%d_%H%M%S)"
LOG_FILE="${LOG_DIR}/morning_${STAMP}.log"
LATEST="${LOG_DIR}/latest.log"

exec > >(tee -a "${LOG_FILE}") 2>&1

echo "=== Morning buy brief $(date -Iseconds) ==="

if [[ -f "${ROOT}/.env" ]]; then
  set -a
  # shellcheck disable=SC1091
  source "${ROOT}/.env" 2>/dev/null || true
  set +a
fi

DATE="${1:-$(python3 -c 'from datetime import date, timedelta; print((date.today()-timedelta(days=1)).isoformat())')}"
TOP="${BUY_BRIEF_TOP:-10}"
FUSION="${BUY_BRIEF_FUSION:-phoenix-fa}"

python3 "${ROOT}/scripts/buy_brief_mobile.py" scan --date "${DATE}" --write
python3 "${ROOT}/scripts/buy_brief_mobile.py" brief --date "${DATE}" --top "${TOP}" --fusion "${FUSION}" --write

ln -sf "${LOG_FILE}" "${LATEST}"
echo "=== Done. Brief: data/output/research/${DATE}/buy_brief.json ==="
