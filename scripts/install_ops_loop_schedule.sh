#!/usr/bin/env bash
# Install or remove macOS LaunchAgent for nightly ops loop (off-market backtest + sync).
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
PLIST_SRC="${ROOT}/launchd/com.mts.ops-loop.plist.example"
PLIST_DST="${HOME}/Library/LaunchAgents/com.mts.ops-loop.plist"
LABEL="com.mts.ops-loop"
GUI="gui/$(id -u)"

usage() {
  cat <<EOF
Usage: $0 [--uninstall|--status|--run-now]

  (default)   Install LaunchAgent — Mon–Fri 02:00 local time
  --uninstall Remove scheduled ops loop
  --status    Show launchd job state
  --run-now   Run ops loop once (same as scheduled job)

Manual run anytime:
  ${ROOT}/scripts/ops_loop_scheduled.sh
  ${ROOT}/scripts/autonomous_daily.sh [YYYY-MM-DD]

Logs:
  ${ROOT}/data/output/logs/ops-loop/
EOF
}

uninstall() {
  launchctl bootout "${GUI}/${LABEL}" 2>/dev/null || true
  rm -f "${PLIST_DST}"
  echo "Removed ${PLIST_DST}"
}

install() {
  if [[ ! -f "${PLIST_SRC}" ]]; then
    echo "Missing ${PLIST_SRC}" >&2
    exit 1
  fi
  mkdir -p "${HOME}/Library/LaunchAgents"
  mkdir -p "${ROOT}/data/output/logs/ops-loop"
  chmod +x "${ROOT}/scripts/ops_loop_scheduled.sh"
  chmod +x "${ROOT}/scripts/autonomous_daily.sh"
  sed "s|ABS_PATH|${ROOT}|g" "${PLIST_SRC}" > "${PLIST_DST}"
  launchctl bootout "${GUI}/${LABEL}" 2>/dev/null || true
  launchctl bootstrap "${GUI}" "${PLIST_DST}"
  launchctl enable "${GUI}/${LABEL}"
  echo "Installed ${PLIST_DST}"
  echo "Schedule: Mon–Fri 02:00 local (edit plist Hour/Minute to change)."
  echo "Test now: ${ROOT}/scripts/ops_loop_scheduled.sh"
}

case "${1:-}" in
  --uninstall) uninstall ;;
  --status)
    launchctl print "${GUI}/${LABEL}" 2>/dev/null || echo "Not installed."
    ;;
  --run-now)
    exec "${ROOT}/scripts/ops_loop_scheduled.sh"
    ;;
  -h|--help) usage ;;
  "") install ;;
  *)
    echo "Unknown option: $1" >&2
    usage
    exit 1
    ;;
esac
