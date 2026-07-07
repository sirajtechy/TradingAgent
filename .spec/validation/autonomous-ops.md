# Autonomous ops validation gates

Gates for unattended engine runs. Human review remains mandatory before trading decisions.

## Gate A — Environment

```bash
./bin/mts config validate
set -a && source .env && set +a   # POLYGON_API_KEY required
```

**Pass:** config validate exit 0; Polygon key set.

## Gate B — Intelligence session (optional same-day)

```bash
./bin/mts loop ops --date YYYY-MM-DD
```

**Pass:** `ok: true`, 3/3 session agents in context cache.  
**Note:** Backtest can run without this; fusion analyze benefits from cache.

## Gate C — Spec integrity

```bash
python scripts/spec_validate.py
```

**Pass:** all feature-map entries have complete triplets.

## Gate D — Daily backtest

```bash
./bin/mts daily
# or explicit:
python3 scripts/backtests/run_master_data_parallel_pilot.py ...
```

**Pass:** master_pilot.json written; exit 0.

## Gate E — Registry + export

```bash
./bin/mts backtest sync
python3 scripts/dashboard/export_eligible_backtest.py --run <path-to-master_pilot.json>
```

**Pass:** registry lists run; eligible JSON/XLSX exist.

## Gate F — Dashboard

```bash
./bin/mts dashboard -b
```

**Pass:** http://localhost:3055/research/backtests loads selected run.

## Gate G — Loop verify (feature work)

```bash
./bin/mts loop verify --feature FEAT-xxx
```

**Pass:** pytest + spec_validate + done-criteria checklist.

## Autonomous sequence (recommended)

1. B → C → D → E → F (daily research)  
2. triage → select → plan → implement → G (feature loop)

## Failure handling

| Failure | Action |
|---------|--------|
| Polygon rate limit | Retry with reduced workers |
| Single ticker error | Logged; universe continues |
| spec_validate fail | Fix missing .spec files before merge |
| TP/FP = 0 | Expected if eval window open (R-BT-003) |
