---
name: chief-summary
description: Load Chief of Staff executive brief — full agent counseling on Phoenix BUY picks with verdicts, extension risk, and desk conflicts.
---

# Chief of Staff summary

Use when the user asks for **chief brief**, **chief of staff summary**, **executive brief**, **full agent counseling**, **why is X still a buy**, or **complete brief after full fusion**.

## Load saved summary (fast)

```bash
ABS_PATH/openclaw/scripts/buy_brief.sh chief --date YYYY-MM-DD
```

Or read JSON directly:

```bash
cat ABS_PATH/data/output/research/YYYY-MM-DD/chief_summary.json
```

Markdown narrative (if present):

```bash
cat ABS_PATH/data/output/research/YYYY-MM-DD/chief_brief_mobile.md
```

## Regenerate pipeline

Requires prior full watchlist analyze:

```bash
ABS_PATH/bin/mts analyze --watchlist --fusion full --export-breakdown --date YYYY-MM-DD
ABS_PATH/openclaw/scripts/buy_brief.sh chief --date YYYY-MM-DD
```

## Dashboard page

Research Lab → **Chief of Staff** → `/research/chief?date=YYYY-MM-DD`

## Response format (mobile)

Lead with:
1. **Signal date** and executive headline (`executive_summary.headline`)
2. **Counts:** actionable / avoid / hold
3. **Top pick** with `chief_action` (not blind Phoenix BUY)
4. Per ticker: Phoenix score vs **chief_verdict**, extension/chase_risk, gate_reason if avoid

Explain clearly when Phoenix says BUY but Chief says **AVOID** (strategy ensemble bearish) or **pullback only** (elevated extension).

## Files

| File | Purpose |
|------|---------|
| `chief_summary.json` | Structured API + dashboard |
| `chief_brief_mobile.md` | Long-form narrative |
| `watchlist_analyze.json` | Full fusion index |
| `*_breakdown.md` | Per-ticker agent breakdown |
