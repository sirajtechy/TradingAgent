#!/usr/bin/env bash
# Apply four-desk OpenClaw agent layout (Chief + Technical, Fundamental, Context).
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
CFG="${HOME}/.openclaw/openclaw.json"

python3 - "$ROOT" "$CFG" <<'PY'
import json
import sys
from pathlib import Path

root = Path(sys.argv[1])
cfg_path = Path(sys.argv[2])

data = json.loads(cfg_path.read_text())

root_s = str(root)
chief_ws = f"{root_s}/openclaw/workspace"
tech_ws = f"{root_s}/openclaw/workspaces/technical-desk"
fund_ws = f"{root_s}/openclaw/workspaces/fundamental-desk"
ctx_ws = f"{root_s}/openclaw/workspaces/context-desk"

data.setdefault("agents", {}).setdefault("defaults", {})
data["agents"]["defaults"]["workspace"] = chief_ws
data["agents"]["defaults"]["repoRoot"] = root_s

models = data["agents"]["defaults"].setdefault("models", {})
models["anthropic/claude-sonnet-4-6"] = {
    "agentRuntime": {"id": "claude-cli"},
}
models["claude-cli/claude-sonnet-4-6"] = {}

data["agents"]["defaults"].setdefault("cliBackends", {})["claude-cli"] = {
    "command": "/Users/sirajuddeeng/.volta/tools/image/node/22.22.0/bin/claude",
}

data["agents"]["list"] = [
    {
        "id": "chief-of-staff",
        "default": True,
        "workspace": chief_ws,
        "identity": {
            "name": "Chief of Staff",
            "theme": "Orchestrator — fuses Technical + Fundamental desks; buy brief & ops pipelines",
            "emoji": "🎯",
        },
        "skills": [
          "trading-orchestrator",
          "buy-brief",
          "chief-summary",
          "ops-loop",
          "daily-unified-pilot",
          "sector-pilot",
        ],
        "model": {
            "primary": "claude-cli/claude-sonnet-4-6",
            "fallbacks": ["ollama/qwen3:14b"],
        },
    },
    {
        "id": "technical-desk",
        "workspace": tech_ws,
        "identity": {
            "name": "Technical Desk",
            "theme": "Phoenix + unified TA + six trader strategies",
            "emoji": "📊",
        },
        "skills": ["phoenix-only", "technical-only"],
        "model": {
            "primary": "ollama/qwen3.6:35b-a3b",
            "fallbacks": ["ollama/qwen3:14b"],
        },
    },
    {
        "id": "fundamental-desk",
        "workspace": fund_ws,
        "identity": {
            "name": "Fundamental Desk",
            "theme": "Quality, growth, value scoring",
            "emoji": "📋",
        },
        "skills": ["fundamental-only"],
        "model": {
            "primary": "ollama/qwen3.6:35b-a3b",
            "fallbacks": ["ollama/qwen3:14b"],
        },
    },
    {
        "id": "context-desk",
        "workspace": ctx_ws,
        "identity": {
            "name": "Context Desk",
            "theme": "Macro, news, insider, sentiment, geopolitics, market summary",
            "emoji": "🌐",
        },
        "skills": [
            "full-intelligence",
            "intelligence-context",
            "registry-agent",
        ],
        "model": {
            "primary": "ollama/qwen3.6:35b-a3b",
            "fallbacks": ["ollama/qwen3:14b"],
        },
    },
]

data.setdefault("skills", {}).setdefault("load", {})
data["skills"]["load"]["extraDirs"] = [
    f"{chief_ws}/skills",
    f"{tech_ws}/skills",
    f"{fund_ws}/skills",
    f"{ctx_ws}/skills",
]

root_s = str(root)
data.setdefault("env", {})
data["env"]["shellEnv"] = {"enabled": True}
data["env"]["vars"] = {
    "MYTRADING_PYTHON": f"{root_s}/.venv/bin/python",
    "PYTHONPATH": root_s,
}

cfg_path.write_text(json.dumps(data, indent=2) + "\n")
print(f"Updated {cfg_path}")
PY

if [[ -x "${ROOT}/.venv/bin/pip" ]]; then
  echo ""
  echo "=== Installing MyTradingSpace editable package (pipelines + paths) ==="
  "${ROOT}/.venv/bin/pip" install -e "${ROOT}" -q
fi

echo ""
echo "=== OpenClaw desk agents ==="
openclaw config validate
echo ""
openclaw agents list 2>&1 || true
echo ""
openclaw skills list 2>&1 | grep -E "trading-orchestrator|buy-brief|phoenix-only|technical-only|fundamental-only|full-intelligence|ops-loop" || openclaw skills list 2>&1 | head -25
echo ""
openclaw gateway restart
sleep 4
openclaw gateway status 2>&1 | grep -E "Runtime|Connectivity|Gateway version" || openclaw gateway status 2>&1 | head -15

cat <<'EOF'

Desk layout (see openclaw/DESK-STRUCTURE.md):

  🎯 Chief of Staff   (chief-of-staff)   — default; fusion + pipelines
  📊 Technical Desk   (technical-desk)   — phoenix-only, technical-only
  📋 Fundamental Desk  (fundamental-desk) — fundamental-only
  🌐 Context Desk     (context-desk)     — full-intelligence, macro/news/…

Add skills: create openclaw/workspaces/<desk>/skills/<name>/SKILL.md
            then append skill name to that agent in ~/.openclaw/openclaw.json

EOF
