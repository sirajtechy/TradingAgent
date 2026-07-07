# Tools — MyTradingSpace orchestrator

## Exec rules (gateway / mobile)

OpenClaw `exec` cwd is often **not** repo root. **Always** use absolute-path wrappers:

| Task | Command |
|------|---------|
| Analyze ticker | `ABS_PATH/bin/mts analyze --ticker TICKER --date YYYY-MM-DD --fusion phoenix-fa` |
| Buy brief / chief | `ABS_PATH/openclaw/scripts/buy_brief.sh …` |
| Ops loop | `ABS_PATH/openclaw/scripts/ops_loop.sh …` |
| Legacy analyze wrapper | `ABS_PATH/openclaw/scripts/orchestrator_analyze.sh …` |

Do **not** run bare `python3`, `python -m pipelines`, or `./bin/mts` without `ABS_PATH`.

## Ops loop (phone)

```bash
ABS_PATH/openclaw/scripts/ops_loop.sh status
ABS_PATH/openclaw/scripts/ops_loop.sh run
ABS_PATH/openclaw/scripts/ops_loop.sh log
```

Schedule on Mac: `ABS_PATH/scripts/install_ops_loop_schedule.sh` (Mon–Fri 02:00).

## Primary command (phoenix-fa)

```bash
ABS_PATH/openclaw/scripts/orchestrator_analyze.sh \
  --ticker TICKER \
  --date YYYY-MM-DD \
  --fusion phoenix-fa
```

Or:

```bash
ABS_PATH/bin/mts analyze --ticker TICKER --date YYYY-MM-DD --fusion phoenix-fa
```

Stdout is **JSON only**. Do not parse human log lines.

## Environment

Required for live data (set in `~/.openclaw/.env` or shell):

- `POLYGON_API_KEY` — Phoenix / technical OHLCV
- `FMP_API_KEY` — if using `--fund-data-source fmp` (default wrapper uses `yfinance`)

Gateway daemon also needs:

- `MYTRADING_PYTHON` — `ABS_PATH/.venv/bin/python`
- `PYTHONPATH` — `ABS_PATH` (repo root; set by setup script)

Install deps once: `cd ABS_PATH && .venv/bin/pip install -e .`

## Fusion modes (`--fusion`)

| Value | Use when |
|-------|----------|
| `phoenix-fa` | **Default** — Phoenix + Fundamental + CWAF fusion |
| `phoenix` | Phoenix only (debug) |
| `fundamental` | Fundamental only (debug) |
| `ta-fa` | Legacy TA+FA LangGraph orchestrator (not Phoenix path) |

## Safety

- Ticker: `[A-Z0-9.-]+` only; reject other characters.
- Date: strict `YYYY-MM-DD`.
- Never interpolate user free text into shell; only pass validated ticker/date flags.
