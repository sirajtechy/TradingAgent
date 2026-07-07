#!/usr/bin/env bash
# Pull Qwen models and restart OpenClaw gateway (background-safe).
set -euo pipefail

LOG="${HOME}/Siraj-Hustle/MyTradingSpace/data/output/logs/openclaw-qwen-setup.log"
mkdir -p "$(dirname "$LOG")"

exec > >(tee -a "$LOG") 2>&1
echo "=== $(date -Iseconds) openclaw qwen model setup ==="

wait_for_model() {
  local model="$1"
  local max_wait="${2:-7200}"
  local elapsed=0
  while ! ollama list | awk 'NR>1 {print $1}' | grep -qx "$model"; do
    if pgrep -f "ollama pull ${model}" >/dev/null 2>&1; then
      echo "waiting for in-flight pull: $model (${elapsed}s)"
    elif (( elapsed == 0 )); then
      echo "pulling: $model"
      ollama pull "$model" &
      local pull_pid=$!
      wait "$pull_pid" || true
    else
      echo "waiting for model: $model (${elapsed}s)"
    fi
    sleep 30
    elapsed=$((elapsed + 30))
    if (( elapsed >= max_wait )); then
      echo "timeout waiting for $model" >&2
      exit 1
    fi
  done
  echo "ready: $model"
}

wait_for_model "qwen3.6:35b-a3b" 60
wait_for_model "qwen3:14b" 7200

echo "validating openclaw config..."
openclaw config validate

echo "restarting gateway..."
openclaw gateway restart
sleep 4

openclaw models list 2>&1 | grep -E "qwen3|default|Tags" || true
openclaw gateway status 2>&1 | grep -E "Runtime|Gateway version|Connectivity" || true

echo "=== done $(date -Iseconds) ==="
echo "Primary: ollama/qwen3.6:35b-a3b | Fallback: ollama/qwen3:14b"
