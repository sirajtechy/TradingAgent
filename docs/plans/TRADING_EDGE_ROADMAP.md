# From research platform to money-making loop — gap analysis & roadmap

**Status:** Phase 0 shipped (`./bin/mts pnl`, `/research/pnl`) · Phases 1–5 proposed
**Last updated:** 2026-09-01

## 0. Honest framing

The platform already *gathers* a lot (Phoenix TA, fundamentals/Shariah, macro, market summary, news,
SEC insider, geopolitics, sentiment, four trader profiles, a portfolio engine). What it did **not** do
was tell you whether acting on those signals makes money. Every backtest label was
*"did T1 print within 15 days?"* — which ignores the stop being hit first, gaps, slippage, and how
much you risk per trade. A 60% target-hit rate can be a losing strategy.

Nothing in this roadmap promises profit. It promises **measurement**: a number for expectancy that is
either positive after costs or isn't, and an operating loop that only grows risk when the evidence says so.

## 1. Gap analysis (what blocks "get money out of it")

| # | Gap | Why it matters | Status |
|---|-----|----------------|--------|
| 1 | Target-hit label ≠ trade P&L | Stop-first, gaps, slippage, time exits all change the answer | **Closed** — `core/evaluation/trade_sim.py` + `expectancy.py` |
| 2 | No sample-size discipline | 5 BUYs/day → a "great month" is noise | **Closed** — verdict gate (n≥30, ≥0.15R, PF≥1.25) |
| 3 | No slice view (score / chase / sector) | Edge is rarely uniform; you need to know *where* Phoenix works | **Closed** — breakdown tables in report + `/research/pnl` |
| 4 | Signals only exist in ad-hoc runs | Expectancy needs a long, continuous signal history | **Open** — schedule `mts daily` + `mts pnl` (Render cron does this) |
| 5 | Exit rules are static (stop / T1 / 15d) | Trailing stops, partial scale-out, ATR exits likely change expectancy materially | **Open** — Phase 2 |
| 6 | Portfolio-level risk absent from P&L | Correlated BUYs in one sector = one bet; heat limits, max positions | **Open** — Phase 3 |
| 7 | Intelligence agents are not validated | Macro/news/insider add colour but there is no evidence they improve P&L | **Open** — Phase 2 (agent-conditioned expectancy) |
| 8 | Paper-trading loop missing | Live-forward is the only test that catches overfitting and data-snooping | **Open** — Phase 4 (broker read-only + paper ledger) |
| 9 | Prod build was broken | `next build` failed on fresh clones (missing legacy JSON, TS narrowing, Suspense) | **Closed** — fixed in this PR; Render deploy possible |
| 10 | Not hosted | Research Lab only on laptop | **Plan shipped** — `render.yaml`, `deploy/render/` |

## 2. Roadmap (each phase is gated by the previous phase's numbers)

### Phase 0 — Measure (shipped)
`./bin/mts pnl` replays every reconciled BUY as a long trade: next-open fill + slippage, Phoenix stop /
T1 with gap-through fills, stop-first on same-bar ambiguity, 15-day time exit. Output: expectancy (R),
profit factor, MAE/MFE, equity curve, drawdown, slices. Dashboard: `/research/pnl`.

**Gate to Phase 1:** ≥30 filled trades **with real Polygon bars** (needs `POLYGON_API_KEY` + continuous daily runs).

### Phase 1 — Accumulate evidence (ops, 1 session)
- Deploy to Render (see `deploy/render/README.md`) so `mts daily` + `mts pnl --lookback-days 60` run every weekday.
- Back-fill: run `mts unified` over a date grid (e.g. every Monday of the last 12 months) → several hundred signals → real expectancy.
- Add `pnl` to `./bin/mts daily` as an optional step so the report refreshes with each run.

### Phase 2 — Find where the edge is (research, 1–2 sessions)
- Parameter sweeps on the simulator: hold 10/15/20/30d, trailing stop (ATR/SMA50 ladder — spec already in `docs/planned-atr-sma50-exit-ladder.md`), partial scale-out at T1.
- **Agent-conditioned expectancy**: slice P&L by macro regime, market-summary state, insider-sale flags, news sentiment. Keep agents that move expectancy; demote the rest to display-only. This is the evidence base `AGENTS.md` requires before touching fusion weights.
- Walk-forward: fit thresholds on months 1–8, verify on 9–12 (`core/evaluation/walk_forward.py` exists).

### Phase 3 — Portfolio & risk overlay (1 session)
- Position sizing from R: fixed-fractional risk (already modelled in the equity curve) → shares per trade given account size.
- Portfolio heat (max open risk), max positions, sector concentration cap, regime guard (`agents/portfolio/regime.py`) as a kill switch.
- Daily "orders sheet": ticker, entry limit, stop, target, size — **advisory**, for a human to enter.

### Phase 4 — Paper trading (1–2 sessions, needs broker sandbox key)
- Read-only broker connection (Alpaca paper / IBKR paper) to record what *would* have been filled.
- Paper ledger: compare simulator P&L vs paper fills → calibrate slippage assumption.
- Alerts (Telegram already wired): new BUY with levels, stop/target hit, drawdown breach.

### Phase 5 — Live (only with human sign-off, per `.loop/policies/risk-guardrails.md`)
- Still human-executed. Automating order placement is explicitly out of scope for this codebase.

## 3. How to read the first real report

- **`insufficient_sample`** — expected for a while; keep accumulating. Don't tune anything yet.
- **`no_edge_at_these_assumptions`** with PF < 1 across all slices — Phoenix as an entry signal doesn't pay at these exits; go to Phase 2 exits before blaming the entries.
- **Edge only in a slice** (e.g. score 70–80, chase risk LOW) — that slice becomes the tradeable universe; hard-filter changes still need quant-risk sign-off.
- Watch **avg MFE vs avg win**: if MFE ≫ win, the exit is leaving money on the table (trailing stop candidate). If MAE ≈ stop distance, stops are too tight.
