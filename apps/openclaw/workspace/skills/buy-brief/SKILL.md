---
name: buy-brief
description: Ranked BUY brief from latest master_pilot — scan universe or deep-dive top tickers with phoenix-fa fusion.
metadata:
  openclaw:
    requires:
      bins: ["python3"]
---

# Buy brief (Chief of Staff)

Use when the user asks **what to buy today**, **buy brief**, **today's buys**, **ranked picks**, **actionable signals**, or **Phoenix BUY list with FA check**.

**Always use the wrapper** (sets repo root + venv; do not call `python3` or `python -m pipelines` directly):

```bash
ABS_PATH/openclaw/scripts/buy_brief.sh scan --write
```

## Fast scan (no fusion — seconds)

From latest `master_pilot.json`:

```bash
ABS_PATH/openclaw/scripts/buy_brief.sh scan --write
```

Optional date: `scan --date YYYY-MM-DD`

## Full brief (recommended — runs phoenix-fa on top N)

Warn user this may take **several minutes** (local Ollama + Python fusion).

```bash
ABS_PATH/openclaw/scripts/buy_brief.sh brief --top 10 --write
```

Options:
- `--date YYYY-MM-DD`
- `--fusion full` (all intelligence agents — slower)
- `--force` (ignore cached analyze JSON)
- `--all-watch` (include low-score WATCH names)

## Load cached brief (instant)

```bash
ABS_PATH/openclaw/scripts/buy_brief.sh load
```

## Chief summary (executive brief)

```bash
ABS_PATH/openclaw/scripts/buy_brief.sh chief --date YYYY-MM-DD
```

## Summarize for user

Lead with **signal_date** and **top_pick**, then a table/list:

| Ticker | Phoenix | Fusion signal | Score | FA conflict? |
|--------|---------|---------------|-------|--------------|

Include:
- `scan_counts.buy` / `watch`
- `summary.buy_with_fa_agreement`
- `actionable` tickers (top 5–10)
- Path to `buy_brief.json` if saved
- If `ok: false`, suggest `ops-loop run` or `./bin/mts daily`

## Mobile phrases

| User says | Action |
|-----------|--------|
| What should I buy today / buy brief | `brief --top 10` or `load` if recent |
| Quick scan / how many BUYs | `scan` |
| Full brief with all agents | `brief --top 8 --fusion full` |
| Yesterday's picks | `load --date YYYY-MM-DD` |

## Do not

- Invent tickers or scores without running the script.
- Pass unsanitized shell text (dates must match YYYY-MM-DD).
