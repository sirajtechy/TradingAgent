#!/usr/bin/env bash
# Fix remote OpenClaw iOS: requires Tailscale Serve (HTTPS/WSS).
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
TS="/Applications/Tailscale.app/Contents/MacOS/Tailscale"
HOSTNAME="$("$TS" status --json 2>/dev/null | python3 -c "
import json,sys
d=json.load(sys.stdin)
print((d.get('Self') or {}).get('DNSName','').rstrip('.'))
" 2>/dev/null || true)"

echo "=== OpenClaw remote WSS fix ==="

if ! "$TS" serve --help >/dev/null 2>&1; then
  echo "Tailscale CLI not found." >&2
  exit 1
fi

# Enable Serve on tailnet (one-time — opens browser if needed)
if ! "$TS" serve status 2>&1 | grep -q "https://"; then
  echo ""
  echo "IMPORTANT: Tailscale Serve must be enabled on your account."
  echo "If serve fails, open this link in your browser (logged into Tailscale):"
  "$TS" serve --bg 18789 2>&1 || true
  echo ""
  echo "After enabling Serve in Tailscale admin, re-run this script."
fi

python3 <<'PY'
import json
from pathlib import Path
p = Path.home() / ".openclaw/openclaw.json"
data = json.loads(p.read_text())
g = data.setdefault("gateway", {})
g["bind"] = "loopback"
g["tailscale"] = {"mode": "serve", "resetOnExit": False}
g.setdefault("auth", {})["allowTailscale"] = True
g["trustedProxies"] = ["127.0.0.1", "::1"]
p.write_text(json.dumps(data, indent=2) + "\n")
print("Updated openclaw.json: loopback + tailscale serve")
PY

openclaw gateway restart
sleep 4
"$TS" serve reset 2>/dev/null || true
"$TS" serve --bg 18789
"$TS" serve status

python3 "$ROOT/scripts/openclaw_ios_setup_qr.py" --wss 2>/dev/null || python3 "$ROOT/scripts/openclaw_ios_setup_qr.py"

echo ""
echo "On iPhone:"
echo "  1. Home Network (not Remote Domain)"
echo "  2. Paste NEW setup code from setup-code.txt"
echo "  3. Turn ON 'Use TLS'"
echo "  4. Connect, then on Mac: openclaw devices list && openclaw devices approve <id>"
