# Siraj 2.0 UI (replaces v1 dashboard for backtesting)

The previous Next.js dashboard at `apps/backtest-dashboard/` is **deprecated** for daily backtesting.

Use Siraj 2.0 instead:

- **API:** `apps/siraj-api/` → http://localhost:8000
- **UI:** `apps/siraj-ui/` → http://localhost:5173 (Backtest Lab is home `/`)

Start:

```bash
./bin/mts siraj dev -b
```

All backtesting (parallel universe, sector, registry sync, confusion matrix) runs from the UI.

Legacy dashboard (optional, port 3055):

```bash
./bin/mts dashboard --background --port 3055
```

Spec: `.spec/features/siraj-platform/`
