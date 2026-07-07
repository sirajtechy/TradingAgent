---
name: technical-only
description: Run unified Technical agent (Phoenix + six trader strategies + technical fusion) for one ticker and date.
metadata:
  openclaw:
    requires:
      bins: ["bash"]
---

# Technical agent only

Use when the user wants **technical analysis**, **TA deep dive**, **strategies blend**, or **Phoenix + traders** without fundamental fusion.

```bash
ABS_PATH/bin/mts analyze --ticker TICKER --date YYYY-MM-DD --fusion technical --strategy-profile blend
```

Summarize from JSON:
- `technical.final_signal` or fused technical signal
- `phoenix.signal`, score, pattern, stage
- `technical.strategy_layers` / meta signals if present
- `pass_enrichment` gate if present
