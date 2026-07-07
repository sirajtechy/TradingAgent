#!/usr/bin/env bash
# Scheduled ops loop entrypoint — logs + autonomous daily pipeline.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

LOG_DIR="${ROOT}/data/output/logs/ops-loop"
mkdir -p "${LOG_DIR}"
STAMP="$(date +%Y-%m-%d_%H%M%S)"
LOG_FILE="${LOG_DIR}/ops-loop_${STAMP}.log"
LATEST="${LOG_DIR}/latest.log"

exec > >(tee -a "${LOG_FILE}") 2>&1

echo "=== MyTradingSpace ops loop started $(date -Iseconds) ==="
echo "ROOT=${ROOT}"

if [[ -f "${ROOT}/.env" ]]; then
  set -a
  # shellcheck disable=SC1091
  source "${ROOT}/.env" 2>/dev/null || true
  set +a
fi

bash "${ROOT}/scripts/autonomous_daily.sh"
EXIT=$?

ln -sf "${LOG_FILE}" "${LATEST}"
echo "=== Ops loop finished exit=${EXIT} $(date -Iseconds) ==="
echo "Log: ${LOG_FILE}"
exit "${EXIT}"
