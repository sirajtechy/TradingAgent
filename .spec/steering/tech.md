# Tech steering — MyTradingSpace

## Stack

| Layer | Technology |
|-------|------------|
| Technical agents | Python 3, LangGraph (Phoenix) |
| Data | Polygon/Massive OHLCV (`POLYGON_API_KEY`, `PHOENIX_POLYGON_ONLY=1`) |
| Intelligence | FMP, FRED, SEC EDGAR, optional OpenAI |
| Registry | SQLite `data/output/backtest_registry/backtests.sqlite` |
| Siraj 2.0 UI | React `apps/siraj-ui/` port **5173** |
| Siraj 2.0 API | FastAPI `apps/siraj-api/` port **8000** |
| Legacy dashboard | Next.js `apps/backtest-dashboard/` port **3055** (deprecated) |
| CLI | `./bin/mts` → `cli/__main__.py`, `pipelines/` |
| Tests | pytest under `tests/` |
| Loop | `.loop/` + `scripts/loop_*.py` |

## Key commands

```bash
set -a && source .env && set +a
python -m pytest tests/ -q
./bin/mts daily
./bin/mts backtest sync
./bin/mts siraj dev -b
./bin/mts dashboard -b   # legacy v1 — prefer Siraj Backtest Lab
./bin/mts loop triage
./bin/mts loop select
./bin/mts loop plan --feature FEAT-xxx
./bin/mts loop verify --feature FEAT-xxx
./bin/mts loop ops --date YYYY-MM-DD
python scripts/spec_validate.py
```

## No-lookahead (mandatory)

- `as_of_date = signal_date` for all indicators and patterns
- Forward prices only for target-hit labeling (`eval_days`, default 15)

## Test markers (target layout)

| Level | Path | Purpose |
|-------|------|---------|
| Unit | `tests/test_*.py` | Per-module |
| Integration | `tests/integration/` (future) | Phoenix → fusion pipeline |
| Backtest | scripts + V-suite | V1–V4 in `.spec/validation/suites.md` |

## Environment

Copy `.env.example` → `.env`. Validate: `./bin/mts config validate`.
