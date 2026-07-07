---
name: registry-agent
description: Run a single registered MyTradingSpace agent (news, insider, sentiment, macro, market_summary, geopolitics, phoenix, fundamental).
metadata:
  openclaw:
    requires:
      bins: ["bash"]
---

# Single registry agent

Use when the user names a specific agent: **news**, **insider**, **sentiment**, **macro**, **market summary**, **geopolitics**, **phoenix**, **fundamental**.

## Ticker agents (require ticker + date)

```bash
ABS_PATH/bin/mts agent AGENT_ID --ticker TICKER --date YYYY-MM-DD
```

Valid ticker agents: `phoenix`, `fundamental`, `news`, `insider`, `sentiment`

## Session agents (date only)

```bash
ABS_PATH/bin/mts agent AGENT_ID --date YYYY-MM-DD
```

Valid session agents: `macro`, `market_summary`, `geopolitics`

Summarize the `envelope` or `native` JSON — signal, score, headline findings.
