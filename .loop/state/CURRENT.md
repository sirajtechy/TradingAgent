# Current work — update at end of each session

> New session prompt: **"Read CURRENT.md and continue the loop."**

## Active track

**Operational verification** — prove engines end-to-end (not new features).

| Field | Value |
|-------|--------|
| Spec | `.spec/features/backtest-evaluation/task.md` |
| Phase | Phase B — Pilot verification |
| Next task | V2 canary backtest (5 tickers) |

## Open checkboxes (priority order)

1. [ ] V2 canary — `.spec/features/backtest-evaluation/task.md` (5-ticker smoke)
2. [ ] End-to-end daily — `.spec/features/autonomous-ops/task.md` (ops → daily → sync → export → dashboard)
3. [ ] Phoenix V1/V2 verify — `.spec/features/phoenix-engine/task.md`

## Done recently (STD + loop wiring)

- `.spec/` scaffold, feature-map, loop plan/verify + spec_validate
- `scripts/autonomous_daily.sh` created
- V4 full universe `unified_master_2026-07-01` + registry sync + eligible export
- Cursor rules: `.cursor/rules/mts-*.mdc`

## Loop commands

```bash
./bin/mts loop triage
./bin/mts loop select
./bin/mts loop plan --feature FEAT-019
# after work:
./bin/mts loop verify --feature FEAT-019
```

## Blocked

- (none)

## Last updated

2026-07-04 — OpenClaw ops-loop skill for mobile control

## OpenClaw mobile (ops loop)

From WhatsApp / OpenClaw app:

- *"Ops loop status"*
- *"Run ops loop"*
- *"Last ops log"*

Backend: `scripts/ops_loop_mobile.py`
