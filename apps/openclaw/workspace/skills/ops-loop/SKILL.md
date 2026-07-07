---
name: ops-loop
description: Run, check status, or read logs for the MyTradingSpace nightly ops loop (backtest, sync, export). Use from mobile for off-market automation.
metadata:
  openclaw:
    requires:
      bins: ["python3", "bash"]
---

# Ops loop (mobile control)

Use when the user asks to **run ops loop**, **ops status**, **last backtest run**, **nightly schedule**, **autonomous daily**, or **sync backtest registry**.

## Commands (replace ABS_PATH with repoRoot)

**Status** (schedule + gateway + last log + yesterday's master_pilot):

```bash
ABS_PATH/openclaw/scripts/ops_loop.sh status
```

**Run full ops loop now** (~7–10 min — warn user):

```bash
ABS_PATH/openclaw/scripts/ops_loop.sh run
```

**Run for a specific signal date**:

```bash
ABS_PATH/openclaw/scripts/ops_loop.sh run-date YYYY-MM-DD
```

**Last log**:

```bash
ABS_PATH/openclaw/scripts/ops_loop.sh log
```

## After run — summarize for user

- `schedule.installed` — is Mon–Fri 2am job active?
- `gateway.running` — can phone reach OpenClaw?
- `yesterday.master_pilot` — path + exists
- Phoenix BUY / eligible counts if present in log tail
- Dashboard: `http://localhost:3055/research/backtests` (Tailscale if remote)
- Errors from `log_tail` if `ok: false`

## Mobile phrases

| User says | Action |
|-----------|--------|
| Ops loop status | `status` |
| Run ops loop / run nightly backtest | `run` |
| Run backtest for DATE | `run-date DATE` |
| Last ops log / what happened last night | `log` |

After ops completes, Chief of Staff can run **buy-brief** (`load` or `brief`).

## Do not

- Re-implement backtest in the model; always exec `ops_loop_mobile.py`.
- Pass unsanitized free text into shell (only validated `YYYY-MM-DD` for run-date).
