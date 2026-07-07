---
name: full-intelligence
description: Run full multi-agent fusion (technical + FA + macro/news/insider/sentiment/geopolitics) for one ticker and date.
metadata:
  openclaw:
    requires:
      bins: ["bash"]
---

# Full intelligence fusion

Use when the user wants the **complete picture**, **all agents**, **full breakdown**, or **intelligence stack** for a ticker.

## Steps

1. Extract **ticker** and **as-of date** (`YYYY-MM-DD`).
2. Run:

```bash
ABS_PATH/bin/mts analyze --ticker TICKER --date YYYY-MM-DD --fusion full --export-breakdown
```

If `--fusion full` is unavailable, use:

```bash
ABS_PATH/bin/mts analyze --ticker TICKER --date YYYY-MM-DD --fusion full --export-breakdown
```

Do **not** use `python -m pipelines` directly — gateway cwd may not be repo root.

3. Parse JSON. Summarize:
   - `fusion.final_signal`, `fusion.orchestrator_score`, `fusion.advisory_verdict`
   - `technical` signal / resilience if present
   - `fundamental` highlights
   - `agent_breakdown` or per-agent sections (macro, news, insider, sentiment, geopolitics)
   - `analyze_json_path` if saved

## Do not

- Invent scores. Always run the pipeline.
