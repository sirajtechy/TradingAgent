# Planned: 151 Trading Strategies — Research Catalog

**Status:** DEFERRED — documentation only; **do not implement strategy code in this phase**  
**Last updated:** 2026-06-19  
**Source readout:** `Personal-Projects/ReverseEngineering/151_Trading_Strategies_Readout.md`  
**Paper:** [151 Trading Strategies](https://ssrn.com/abstract=3247865) — Kakushadze & Serur (SSRN, August 2018)

---

## What this artifact is

A structured readout of **160–170 named strategies** (authors count sub-strategies differently than the “151” title) across 19 asset classes, with payoff tables, style tags, and an appendix on **out-of-sample backtesting** (delay-0 vs delay-1, universe selection, linear cost model, Sharpe / cents-per-share metrics). The original paper includes **R backtesting source code**.

This doc maps the readout to MyTradingSpace — what we already approximate, what is out of scope, and what could enter the Research Lab as future modules.

---

## Category inventory (from readout)

| # | Category | Count | Relevance to halal US equity stack |
|---|----------|------:|-------------------------------------|
| 1 | Options | ~56 | Low — not in production universe |
| 2 | **Stocks** | ~20 | **High** — momentum, MA, pairs, event-driven overlap |
| 3 | **ETFs** | ~8 | Medium — sector rotation parallels portfolio themes |
| 4 | Fixed Income | ~15 | Low |
| 5 | Indexes | ~5 | Medium — dispersion / vol targeting concepts |
| 6 | Volatility | ~7 | Low–medium |
| 7 | FX | ~6 | Low |
| 8 | Commodities | ~6 | Low |
| 9 | Futures | ~7 | Low |
| 10–19 | Structured, convertibles, tax, misc, distressed, RE, cash, crypto, macro, infra | varies | Mostly out of scope |

**Stock strategies with direct thematic overlap:**

| # | Strategy | MyTradingSpace analog |
|---|----------|----------------------|
| 57 | Price-Momentum | `agents/portfolio/scorer.py` cross-sectional momentum |
| 58 | Earnings-Momentum | Partial — Moglen earnings-gap module; FA catalyst scoring |
| 59 | Value | Fundamental agent B/P, Lynch fair value (PIT EPS) |
| 60 | Low-Volatility Anomaly | Not implemented |
| 62 | Multifactor Portfolio | Portfolio conviction blend + optional full-agent enrich |
| 63 | Residual Momentum | Not implemented |
| 64–67 | Pairs / Mean-Reversion clusters | Not implemented |
| 68–70 | Moving Average crossovers | Phoenix stage/MA structure; Breitstein timing |
| 71–72 | Support/Resistance, Donchian channel | Phoenix pattern library partial overlap |
| 73 | M&A event-driven | Not implemented |
| 74 | ML KNN single-stock | Not implemented |
| 75 | StatArb optimization | Not implemented |
| 77 | Alpha Combos | Orchestrator `fusion_full` + strategy `blend` meta-signals |

---

## Paper backtesting principles (appendix — adopt for our confusion matrix work)

1. **100% out-of-sample** — risk/universe data must not peek forward.
2. **Delay-0 vs Delay-1** — delay-0 uses overnight return (borderline in-sample); delay-1 uses prior-day signal (truly OOS). Our Phoenix backtest uses signal at month open → evaluate forward window (see `agents/orchestrator/backtest_phoenix.py`).
3. **Universe selection** — top-N by ADDV, recomputed every *d* days; pin universe files (`docs/BACKTEST_PLAYBOOK.md`).
4. **Position sizing** — dollar bounds vs ADDV.
5. **Cost model** — linear τ = η·σ/A; document in run manifest.

These align with existing `docs/BACKTEST_PLAYBOOK.md` and `docs/BACKTEST_OUTPUT_FORMAT.md`.

---

## Fit to MyTradingSpace (future — not built)

| System area | Fit |
|-------------|-----|
| **Phoenix** | Stock strategies #68–72 (trend/technical) overlap Phoenix stage + VCP detection. Paper’s delay-1 discipline should govern any Phoenix rule import. |
| **4 strategy modules** | Minervini ≈ momentum + VCP (#57, #68–70); Moglen ≈ gap/earnings (#58); Breitstein ≈ intraday timing overlay; McIntosh ≈ concentration / position tiers. `agents/strategies/fusion.py` `build_meta_signals` is the local “alpha combo” (#77). |
| **Portfolio engine** | ETF sector rotation (#78–85) parallels `./bin/mts portfolio backtest` sector themes; FRR rebalancer is our production rotation logic. |
| **Research Lab** | Catalog could power a **strategy browser** on `/research/analyze` — “which paper strategies does this ticker resemble?” Requires scoring adapters, not raw formula ports. |
| **Intelligence agents** | Global macro (#168–171) overlaps macro/geopolitics agents; crypto sentiment (#167) out of scope. |

---

## Recommended implementation phases (when promoted from DEFERRED)

### Phase A — Taxonomy & tagging (docs + JSON schema)

- Add `data/research/151_strategies_index.json` with `{id, name, asset_class, style, mts_module, status}`.
- Tag each entry: `implemented | partial | research | out_of_scope`.
- Link to readout anchors in `151_Trading_Strategies_Readout.md`.

### Phase B — Stock momentum / MA pilots (backtest only)

- Port **#57 Price-Momentum** and **#68 Single MA** as isolated engines under `scripts/backtests/` (register via `run_trading.py backtest --engine`).
- Reuse `core/universe/` confusion matrix helpers; compare vs Phoenix BUY precision on same halal universe.

### Phase C — Pairs / mean-reversion (new module)

- **#64 Pairs Trading** — requires correlation universe + halal pair filter; new agent or `agents/strategies/pairs/`.

### Phase D — Research Lab UI

- Strategy catalog panel + “paper strategy match %” on analyze page (read-only, no live trading).

---

## Explicit non-goals (this catalog)

- Options, fixed income, FX, futures payoff implementations.
- Tax arbitrage, distressed, illicit cash strategies (readout items #140–142, #161, #165) — descriptive only in source paper.
- Replacing Phoenix + FA production fusion — catalog is **research expansion**, not daily pipeline change.

---

## References

- Full readout: `/Users/sirajuddeeng/Siraj-Hustle/Personal-Projects/ReverseEngineering/151_Trading_Strategies_Readout.md`
- Strategy modules: `agents/strategies/`, `agents/strategies/fusion.py`
- Portfolio momentum: `docs/specs/PORTFOLIO_ENGINE.md`
- Confusion matrix plan: `docs/confusion-matrix-backtest-plan.md`
- System map: `docs/MYTRADINGSPACE_ONE_PAGER.md`
