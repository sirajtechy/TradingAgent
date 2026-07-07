#!/usr/bin/env python3
"""Generate OpenClaw iOS pairing QR + setup code (Tailscale gateway)."""

from __future__ import annotations

import base64
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "output" / "logs" / "openclaw-ios-pair"
OPENCLAW_JSON = Path.home() / ".openclaw" / "openclaw.json"
TAILSCALE = Path("/Applications/Tailscale.app/Contents/MacOS/Tailscale")


def tailscale_ip() -> str:
    if TAILSCALE.is_file():
        ip = subprocess.check_output([str(TAILSCALE), "ip", "-4"], text=True).strip()
        if ip:
            return ip
    raise SystemExit("Tailscale not connected. Open Tailscale app and sign in.")


def tailscale_hostname() -> str:
    if TAILSCALE.is_file():
        raw = subprocess.check_output([str(TAILSCALE), "status", "--json"], text=True)
        data = json.loads(raw)
        dns = (data.get("Self") or {}).get("DNSName") or ""
        return str(dns).rstrip(".")
    return ""


def main() -> int:
    try:
        import qrcode
    except ImportError:
        print("Install: pip3 install 'qrcode[pil]'", file=sys.stderr)
        return 1

    cfg = json.loads(OPENCLAW_JSON.read_text(encoding="utf-8"))
    token = (cfg.get("gateway") or {}).get("auth", {}).get("token", "")
    if not token:
        print("No gateway.auth.token in ~/.openclaw/openclaw.json", file=sys.stderr)
        return 1

    port = (cfg.get("gateway") or {}).get("port", 18789)
    use_wss = "--wss" in sys.argv
    if use_wss:
        host = tailscale_hostname()
        if not host:
            raise SystemExit("Could not resolve Tailscale MagicDNS hostname.")
        url = f"wss://{host}"
    else:
        ip = tailscale_ip()
        url = f"ws://{ip}:{port}"
    payload = {"url": url, "token": token}
    setup_code = base64.urlsafe_b64encode(
        json.dumps(payload, separators=(",", ":")).encode()
    ).decode().rstrip("=")

    OUT.mkdir(parents=True, exist_ok=True)
    png = OUT / "openclaw-ios-pair-qr.png"
    qr = qrcode.QRCode(version=None, box_size=8, border=2)
    qr.add_data(setup_code)
    qr.make(fit=True)
    qr.make_image(fill_color="black", back_color="white").save(png)

    (OUT / "setup-code.txt").write_text(
        f"Gateway: {url}\n\nSetup code:\n{setup_code}\n", encoding="utf-8"
    )
    (OUT / "index.html").write_text(
        f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>OpenClaw iOS Pair</title>
<style>body{{font-family:system-ui;max-width:420px;margin:2rem auto;text-align:center}}
img{{max-width:100%}}</style></head>
<body>
<h1>OpenClaw iOS — scan to pair</h1>
<p>Tailscale on iPhone → OpenClaw → Settings → Gateway → Scan QR</p>
<img src="openclaw-ios-pair-qr.png" width="360" alt="QR">
<p>Mac: <code>openclaw devices list</code> → <code>openclaw devices approve &lt;id&gt;</code></p>
</body></html>""",
        encoding="utf-8",
    )

    print(f"QR:      {png}")
    print(f"Page:    {OUT / 'index.html'}")
    print(f"Gateway: {url}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
