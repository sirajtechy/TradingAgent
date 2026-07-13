"use client";

import { useCallback, useEffect, useState } from "react";
import {
  BookOpen,
  Calculator,
  Loader2,
  Briefcase,
} from "lucide-react";
import { fmtMoney } from "../research/analyze/analyzeUi";

type PlanDoc = {
  ok?: boolean;
  error?: string;
  ticker?: string;
  advice?: string;
  levels?: { entry_price?: number; stop_price?: number; target_price?: number; reward_risk?: number };
  sizing?: {
    shares?: number;
    position_value?: number;
    dollar_risk?: number;
    pct_of_account?: number;
    portfolio_heat_pct?: number;
  };
  regime?: { state?: string; exposure_pct?: number; deployable_capital?: number };
  setup?: { phoenix_signal?: string; phoenix_score?: number; chase_risk?: string; sector?: string };
};

type Position = {
  id: string;
  ticker: string;
  sector?: string;
  shares: number;
  entry_date: string;
  entry_price: number;
  stop_price?: number;
  target_price?: number;
  market_value?: number;
  broker_synced?: boolean;
  exit_advice?: {
    last_price?: number;
    pnl_pct?: number;
    pnl_dollars?: number;
    r_multiple?: number;
    days_held?: number;
    action?: string;
    reason?: string;
    urgency?: string;
    price_source?: "ib_live" | "polygon_eod";
    stop_is_assumed?: boolean;
    target_is_assumed?: boolean;
    stop_price_used?: number;
    target_price_used?: number;
  };
};

type BrokerFeed = {
  connected?: boolean;
  as_of?: string | null;
  account?: string | null;
  cash?: {
    total_cash_value?: number | null;
    net_liquidation?: number | null;
    buying_power?: number | null;
    gross_position_value?: number | null;
  } | null;
};

type PositionsDoc = {
  ok?: boolean;
  summary?: { open_count?: number; total_market_value?: number; portfolio_heat_pct?: number; cash_approx?: number };
  broker_feed?: BrokerFeed;
  positions?: Position[];
  config?: { account_size?: number };
};

type JournalDoc = {
  ok?: boolean;
  scorecard?: {
    total_pnl?: number;
    win_rate_pct?: number | null;
    avg_win?: number | null;
    avg_loss?: number | null;
    expectancy_per_trade?: number | null;
    signal_precision_backtest_pct?: number | null;
    drift_note?: string | null;
  };
  recent_trades?: Array<{
    ticker: string;
    pnl_dollars?: number;
    pnl_pct?: number;
    r_multiple?: number | null;
    exit_reason?: string;
    hold_days?: number;
  }>;
};

function urgencyClass(u?: string) {
  if (u === "high") return "text-red-400";
  if (u === "medium") return "text-amber-400";
  return "text-emerald-400";
}

export function DeskScreensPhase235({
  signalDate,
  planTicker,
  onPlanTicker,
}: {
  signalDate?: string;
  planTicker: string;
  onPlanTicker: (t: string) => void;
}) {
  const [plan, setPlan] = useState<PlanDoc | null>(null);
  const [planLoading, setPlanLoading] = useState(false);
  const [positions, setPositions] = useState<PositionsDoc | null>(null);
  const [journal, setJournal] = useState<JournalDoc | null>(null);
  const [posLoading, setPosLoading] = useState(true);
  const [openForm, setOpenForm] = useState<{ shares: string; thesis: string }>({ shares: "", thesis: "" });

  const loadPlan = useCallback(
    (ticker: string) => {
      if (!ticker) return;
      setPlanLoading(true);
      const q = signalDate ? `?ticker=${ticker}&date=${signalDate}` : `?ticker=${ticker}`;
      fetch(`/api/desk/plan${q}`)
        .then((r) => r.json())
        .then((d: PlanDoc) => setPlan(d))
        .finally(() => setPlanLoading(false));
    },
    [signalDate],
  );

  const loadPositions = useCallback(() => {
    setPosLoading(true);
    fetch("/api/desk/positions")
      .then((r) => r.json())
      .then((d: PositionsDoc) => setPositions(d))
      .finally(() => setPosLoading(false));
  }, []);

  const loadJournal = useCallback(() => {
    fetch("/api/desk/journal")
      .then((r) => r.json())
      .then((d: JournalDoc) => setJournal(d));
  }, []);

  useEffect(() => {
    loadPositions();
    loadJournal();
  }, [loadPositions, loadJournal]);

  useEffect(() => {
    if (planTicker) loadPlan(planTicker);
  }, [planTicker, loadPlan]);

  const openPosition = async () => {
    if (!plan?.ok || !plan.levels?.entry_price) return;
    const shares = parseFloat(openForm.shares) || plan.sizing?.shares || 0;
    if (shares <= 0) return;
    const res = await fetch("/api/desk/positions", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        ticker: plan.ticker,
        shares,
        entry: plan.levels.entry_price,
        stop: plan.levels.stop_price,
        target: plan.levels.target_price,
        date: signalDate,
        thesis: openForm.thesis,
        sector: plan.setup?.sector || "",
      }),
    });
    const d = await res.json();
    if (d.ok) {
      setOpenForm({ shares: "", thesis: "" });
      loadPositions();
      loadJournal();
    } else {
      alert(d.error || "Failed to open position");
    }
  };

  return (
    <>
      {/* Screen 3 — Trade Planner */}
      <section>
        <h2 className="text-xs uppercase tracking-widest text-[var(--text-dim)] mb-3 flex items-center gap-2">
          <Calculator className="w-4 h-4" /> Screen 3 — Trade Planner
        </h2>
        <div className="rounded-xl border border-[var(--border)] bg-[var(--bg-card)] p-5">
          <div className="flex flex-wrap gap-2 mb-4">
            <input
              className="px-3 py-2 rounded-lg bg-[var(--bg)] border border-[var(--border)] text-sm w-28"
              placeholder="Ticker"
              value={planTicker}
              onChange={(e) => onPlanTicker(e.target.value.toUpperCase())}
            />
            <button
              type="button"
              onClick={() => loadPlan(planTicker)}
              disabled={!planTicker || planLoading}
              className="px-3 py-2 rounded-lg bg-emerald-600/20 border border-emerald-500/30 text-emerald-300 text-sm disabled:opacity-50"
            >
              {planLoading ? <Loader2 className="w-4 h-4 animate-spin" /> : "Calculate size"}
            </button>
          </div>

          {plan && !plan.ok && (
            <p className="text-sm text-red-400">{plan.error}</p>
          )}

          {plan?.ok && (
            <div className="grid md:grid-cols-3 gap-4 text-sm">
              <div>
                <div className="text-xs text-[var(--text-dim)] uppercase mb-1">Levels</div>
                <div>Entry {fmtMoney(plan.levels?.entry_price ?? 0)}</div>
                <div>Stop {fmtMoney(plan.levels?.stop_price ?? 0)}</div>
                <div>Target {fmtMoney(plan.levels?.target_price ?? 0)}</div>
                <div className="text-[var(--text-dim)] mt-1">R:R {plan.levels?.reward_risk ?? "—"}</div>
              </div>
              <div>
                <div className="text-xs text-[var(--text-dim)] uppercase mb-1">Size (1% risk)</div>
                <div className="text-2xl font-bold">{plan.sizing?.shares ?? 0} sh</div>
                <div>{fmtMoney(plan.sizing?.position_value ?? 0)} · risk {fmtMoney(plan.sizing?.dollar_risk ?? 0)}</div>
                <div className="text-[var(--text-dim)]">{plan.sizing?.pct_of_account ?? 0}% of account</div>
                <div className="text-[var(--text-dim)]">Heat {plan.sizing?.portfolio_heat_pct ?? 0}%</div>
              </div>
              <div>
                <div className="text-xs text-[var(--text-dim)] uppercase mb-1">Regime</div>
                <div>{plan.regime?.state?.replace(/_/g, " ")} · {plan.regime?.exposure_pct}% deploy</div>
                <p className="text-[var(--text-dim)] mt-2">{plan.advice}</p>
                <div className="mt-3 flex gap-2">
                  <input
                    className="px-2 py-1 rounded bg-[var(--bg)] border border-[var(--border)] w-20 text-xs"
                    placeholder="Shares"
                    value={openForm.shares}
                    onChange={(e) => setOpenForm((f) => ({ ...f, shares: e.target.value }))}
                  />
                  <button
                    type="button"
                    onClick={openPosition}
                    className="px-2 py-1 rounded bg-emerald-600/30 text-emerald-200 text-xs border border-emerald-500/30"
                  >
                    Open position
                  </button>
                </div>
              </div>
            </div>
          )}
        </div>
      </section>

      {/* Screen 4 — Open Positions */}
      <section>
        <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
          <h2 className="text-xs uppercase tracking-widest text-[var(--text-dim)] flex items-center gap-2">
            <Briefcase className="w-4 h-4" /> Screen 4 — Open Positions
          </h2>
          {positions?.broker_feed?.connected ? (
            <span className="inline-flex items-center gap-1.5 text-xs text-emerald-400">
              <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse" />
              IB live · {positions.broker_feed.account}
              {positions.broker_feed.as_of && (
                <span className="text-[var(--text-dim)]">
                  · {new Date(positions.broker_feed.as_of).toLocaleTimeString()}
                </span>
              )}
            </span>
          ) : (
            <span className="text-xs text-[var(--text-dim)]">
              Broker feed offline — prices from yesterday&apos;s close
            </span>
          )}
        </div>
        {posLoading ? (
          <Loader2 className="w-5 h-5 animate-spin text-[var(--text-dim)]" />
        ) : (
          <>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mb-4 text-sm">
              <div className="rounded-lg border border-[var(--border)] p-3">
                <div className="text-xs text-[var(--text-dim)]">Open</div>
                <div className="text-xl font-bold">{positions?.summary?.open_count ?? 0}</div>
              </div>
              <div className="rounded-lg border border-[var(--border)] p-3">
                <div className="text-xs text-[var(--text-dim)]">Market value</div>
                <div className="text-xl font-bold">{fmtMoney(positions?.summary?.total_market_value ?? 0)}</div>
              </div>
              <div className="rounded-lg border border-[var(--border)] p-3">
                <div className="text-xs text-[var(--text-dim)]">Portfolio heat</div>
                <div className="text-xl font-bold">{positions?.summary?.portfolio_heat_pct ?? 0}%</div>
              </div>
              <div className="rounded-lg border border-[var(--border)] p-3">
                <div className="text-xs text-[var(--text-dim)]">
                  {positions?.broker_feed?.cash?.total_cash_value != null ? "Cash (IB)" : "Cash approx"}
                </div>
                <div className="text-xl font-bold">{fmtMoney(positions?.summary?.cash_approx ?? 0)}</div>
              </div>
            </div>

            {positions?.broker_feed?.cash?.net_liquidation != null && (
              <div className="grid grid-cols-2 md:grid-cols-3 gap-3 mb-4 text-sm">
                <div className="rounded-lg border border-[var(--border)] p-3">
                  <div className="text-xs text-[var(--text-dim)]">Net liquidation (IB)</div>
                  <div className="text-lg font-semibold">{fmtMoney(positions.broker_feed.cash.net_liquidation ?? 0)}</div>
                </div>
                <div className="rounded-lg border border-[var(--border)] p-3">
                  <div className="text-xs text-[var(--text-dim)]">Buying power</div>
                  <div className="text-lg font-semibold">{fmtMoney(positions.broker_feed.cash.buying_power ?? 0)}</div>
                </div>
                <div className="rounded-lg border border-[var(--border)] p-3">
                  <div className="text-xs text-[var(--text-dim)]">Gross position value</div>
                  <div className="text-lg font-semibold">{fmtMoney(positions.broker_feed.cash.gross_position_value ?? 0)}</div>
                </div>
              </div>
            )}

            {(positions?.positions?.length ?? 0) === 0 ? (
              <div className="rounded-xl border border-[var(--border)] p-6 text-center text-[var(--text-dim)] text-sm">
                No open positions. Plan a trade above, then record the fill.
              </div>
            ) : (
              <div className="space-y-3">
                {positions?.positions?.map((p) => (
                  <div key={p.id} className="rounded-xl border border-[var(--border)] bg-[var(--bg-card)] p-4 text-sm">
                    <div className="flex flex-wrap justify-between gap-2">
                      <div>
                        <span className="font-bold text-lg">{p.ticker}</span>
                        <span className="text-[var(--text-dim)] ml-2">{p.shares} sh @ {fmtMoney(p.entry_price)} avg cost</span>
                        {p.broker_synced && (
                          <span className="ml-2 text-[10px] text-sky-400 border border-sky-500/30 bg-sky-500/10 rounded px-1.5 py-0.5">
                            broker-synced
                          </span>
                        )}
                      </div>
                      <div className="text-right">
                        <div className={`font-medium ${urgencyClass(p.exit_advice?.urgency)}`}>
                          {p.exit_advice?.action?.replace(/_/g, " ") ?? "hold"}
                        </div>
                        {p.market_value != null && (
                          <div className="text-xs text-[var(--text-dim)]">{fmtMoney(p.market_value)} mkt value</div>
                        )}
                      </div>
                    </div>
                    <div className="grid md:grid-cols-4 gap-2 mt-2 text-[var(--text-dim)]">
                      <div>
                        Last {fmtMoney(p.exit_advice?.last_price ?? p.entry_price)}
                        {p.exit_advice?.price_source === "ib_live" && (
                          <span className="ml-1 text-[10px] text-emerald-400">live</span>
                        )}
                      </div>
                      <div className={(p.exit_advice?.pnl_dollars ?? 0) >= 0 ? "text-emerald-400" : "text-red-400"}>
                        {p.exit_advice?.pnl_dollars != null ? fmtMoney(p.exit_advice.pnl_dollars) : "—"}
                        {p.exit_advice?.pnl_pct != null ? ` (${p.exit_advice.pnl_pct > 0 ? "+" : ""}${p.exit_advice.pnl_pct}%)` : ""}
                      </div>
                      <div>{p.exit_advice?.r_multiple != null ? `${p.exit_advice.r_multiple}R` : "—"}</div>
                      <div>{p.exit_advice?.days_held ?? 0}d held</div>
                    </div>
                    <div className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-xs text-[var(--text-dim)]">
                      <span>
                        Stop {fmtMoney(p.exit_advice?.stop_price_used ?? 0)}
                        {p.exit_advice?.stop_is_assumed && (
                          <span className="ml-1 text-amber-400">(assumed, not set)</span>
                        )}
                      </span>
                      <span>
                        Target {fmtMoney(p.exit_advice?.target_price_used ?? 0)}
                        {p.exit_advice?.target_is_assumed && (
                          <span className="ml-1 text-amber-400">(assumed, not set)</span>
                        )}
                      </span>
                    </div>
                    <p className="mt-2 text-xs">{p.exit_advice?.reason}</p>
                  </div>
                ))}
              </div>
            )}
          </>
        )}
      </section>

      {/* Screen 5 — Journal */}
      <section>
        <h2 className="text-xs uppercase tracking-widest text-[var(--text-dim)] mb-3 flex items-center gap-2">
          <BookOpen className="w-4 h-4" /> Screen 5 — Journal & Scorecard
        </h2>
        <div className="grid md:grid-cols-5 gap-3 mb-4 text-sm">
          {[
            ["Total P&L", fmtMoney(journal?.scorecard?.total_pnl ?? 0)],
            ["Win rate", journal?.scorecard?.win_rate_pct != null ? `${journal.scorecard.win_rate_pct}%` : "—"],
            ["Avg win", journal?.scorecard?.avg_win != null ? fmtMoney(journal.scorecard.avg_win) : "—"],
            ["Avg loss", journal?.scorecard?.avg_loss != null ? fmtMoney(journal.scorecard.avg_loss) : "—"],
            ["Expectancy", journal?.scorecard?.expectancy_per_trade != null ? fmtMoney(journal.scorecard.expectancy_per_trade) : "—"],
          ].map(([label, val]) => (
            <div key={label} className="rounded-lg border border-[var(--border)] p-3">
              <div className="text-xs text-[var(--text-dim)]">{label}</div>
              <div className="text-lg font-bold">{val}</div>
            </div>
          ))}
        </div>
        {journal?.scorecard?.drift_note && (
          <p className="text-xs text-[var(--text-dim)] mb-3">{journal.scorecard.drift_note}</p>
        )}
        {(journal?.recent_trades?.length ?? 0) === 0 ? (
          <div className="rounded-xl border border-[var(--border)] p-6 text-center text-[var(--text-dim)] text-sm">
            Closed trades appear here after you close a position.
          </div>
        ) : (
          <div className="overflow-x-auto rounded-xl border border-[var(--border)]">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-[var(--border)] bg-[var(--bg-card)] text-left text-xs uppercase text-[var(--text-dim)]">
                  <th className="p-3">Ticker</th>
                  <th className="p-3">P&L</th>
                  <th className="p-3">R</th>
                  <th className="p-3">Days</th>
                  <th className="p-3">Exit</th>
                </tr>
              </thead>
              <tbody>
                {journal?.recent_trades?.map((t, i) => (
                  <tr key={`${t.ticker}-${i}`} className="border-b border-[var(--border)]/50">
                    <td className="p-3 font-medium">{t.ticker}</td>
                    <td className={`p-3 font-mono ${(t.pnl_dollars ?? 0) >= 0 ? "text-emerald-400" : "text-red-400"}`}>
                      {fmtMoney(t.pnl_dollars ?? 0)} ({t.pnl_pct != null ? `${t.pnl_pct}%` : "—"})
                    </td>
                    <td className="p-3">{t.r_multiple ?? "—"}</td>
                    <td className="p-3">{t.hold_days ?? "—"}</td>
                    <td className="p-3 text-[var(--text-dim)]">{t.exit_reason}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </>
  );
}
