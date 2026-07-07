---
name: intelligence-context
description: Run session intelligence agents (macro, market_summary, geopolitics) for a market date — no ticker required.
metadata:
  openclaw:
    requires:
      bins: ["bash"]
---

# Market intelligence context

Use for **macro today**, **market summary**, **geopolitics**, **session context**, or **what is the market backdrop on DATE**.

```bash
ABS_PATH/bin/mts context --date YYYY-MM-DD
```

Summarize each agent in `agents`: macro, market_summary, geopolitics — key scores, regime, risks.
