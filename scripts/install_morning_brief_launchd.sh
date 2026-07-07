#!/usr/bin/env bash
# Install Mon–Fri 6:30 AM buy brief LaunchAgent.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
LABEL="com.mts.morning-brief"
PLIST_SRC="${ROOT}/launchd/com.mts.morning-brief.plist.example"
PLIST_DST="${HOME}/Library/LaunchAgents/${LABEL}.plist"

sed "s|ABS_PATH|${ROOT}|g" "${PLIST_SRC}" > "${PLIST_DST}"
launchctl bootout "gui/$(id -u)/${LABEL}" 2>/dev/null || true
launchctl bootstrap "gui/$(id -u)" "${PLIST_DST}"
launchctl enable "gui/$(id -u)/${LABEL}" 2>/dev/null || true

echo "Installed ${PLIST_DST}"
echo "Schedule: Mon–Fri 6:30 local → scripts/morning_buy_brief.sh"
echo "Logs: ${ROOT}/data/output/logs/buy-brief/"
