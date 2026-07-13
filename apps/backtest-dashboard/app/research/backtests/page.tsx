"use client";

import { Suspense } from "react";
import Link from "next/link";
import TechnicalBacktestLab from "./TechnicalBacktestLab";

export default function BacktestsPage() {
  return (
    <>
      <div className="px-5 pt-4 text-xs text-[var(--text-dim)]">
        Tip: run backtests from{" "}
        <Link href="/backtest-lab" className="text-emerald-400 hover:underline">
          Backtest Lab
        </Link>{" "}
        home — parallel universe + lake campaign.
      </div>
      <Suspense
        fallback={
          <div className="p-6 text-sm text-[var(--text-dim)]">Loading technical backtest…</div>
        }
      >
        <TechnicalBacktestLab />
      </Suspense>
    </>
  );
}
