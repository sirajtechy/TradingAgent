#!/usr/bin/env bash
# Tailscale + OpenClaw iOS remote setup (Option B — away from home).
# Run on Mac after Tailscale is installed and logged in on Mac + iPhone.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OPENCLAW_JSON="${HOME}/.openclaw/openclaw.json"

echo "=== OpenClaw Tailscale setup (MyTradingSpace) ==="

if ! command -v tailscale >/dev/null 2>&1; then
  echo "Install Tailscale on Mac first:"
  echo "  brew install --cask tailscale"
  echo "  Open Tailscale from Applications and sign in."
  exit 1
fi

if ! tailscale status >/dev/null 2>&1; then
  echo "Tailscale is not running. Open the Tailscale app and sign in, then re-run this script."
  echo "  Or: tailscale up"
  exit 1
fi

TS_IP="$(tailscale ip -4 2>/dev/null | head -1 || true)"
if [[ -z "${TS_IP}" ]]; then
  echo "Could not get Tailscale IPv4. Is this machine connected?" >&2
  exit 1
fi

echo "Tailscale IP: ${TS_IP}"

python3 <<'PY'
import json
from pathlib import Path
p = Path.home() / ".openclaw" / "openclaw.json"
data = json.loads(p.read_text())
data.setdefault("discovery", {})["wideArea"] = {"enabled": True}
data["gateway"]["bind"] = "tailnet"
p.write_text(json.dumps(data, indent=2) + "\n")
print("OpenClaw config: gateway.bind=tailnet, discovery.wideArea.enabled=true")
PY

if command -v openclaw >/dev/null 2>&1; then
  echo "=== Optional: wide-area DNS for auto-discovery on iOS ==="
  openclaw dns setup --apply 2>/dev/null || echo "(Skip if dns setup fails — use Manual Host below)"

  echo "=== Restarting gateway ==="
  openclaw gateway restart
  sleep 2
  openclaw gateway status | head -12
fi

MAC_NAME="$(scutil --get ComputerName 2>/dev/null || hostname -s)"
OUT="${ROOT}/data/output/logs/openclaw-tailscale-setup.txt"
mkdir -p "$(dirname "${OUT}")"
cat > "${OUT}" <<EOF
MyTradingSpace — OpenClaw iOS (Tailscale)
Generated: $(date -Iseconds)

Mac Tailscale IP: ${TS_IP}
Gateway port: 18789
Gateway bind: tailnet (Tailscale only — not public internet)

--- iPhone setup (OpenClaw app) ---
1. Install Tailscale from App Store and sign in (same account as Mac).
2. Open OpenClaw → Settings → Gateway.
3. Enable Manual Host:
   Host: ${TS_IP}
   Port: 18789
4. Connect. If prompted, on Mac run:
   openclaw devices list
   openclaw devices approve <requestId>
5. Test in chat: "Ops loop status"

--- Verify on Mac ---
curl -fsS "http://${TS_IP}:18789/healthz" || echo "(healthz may require auth token)"

openclaw nodes status
python3 ${ROOT}/scripts/ops_loop_mobile.py status

Docs: https://docs.openclaw.ai/platforms/ios
EOF

echo ""
echo "=== Done ==="
cat "${OUT}"
echo ""
echo "Saved: ${OUT}"
