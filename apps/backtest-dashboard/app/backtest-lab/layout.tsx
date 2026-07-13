"use client";

import { AppNav } from "../components/AppNav";

export default function BacktestLabLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="flex min-h-screen bg-[var(--bg)] text-[var(--text)]">
      <aside className="w-52 shrink-0 border-r border-[var(--border)] bg-[var(--bg-card)] flex flex-col">
        <div className="p-4 border-b border-[var(--border)]">
          <div className="flex items-center gap-2">
            <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-indigo-500 to-emerald-600 flex items-center justify-center text-white font-bold text-sm">
              B
            </div>
            <div>
              <div className="font-semibold text-sm">Backtest Lab</div>
              <div className="text-[10px] text-[var(--text-dim)]">Is the strategy precise?</div>
            </div>
          </div>
        </div>
        <AppNav />
      </aside>
      <main className="flex-1 overflow-auto">{children}</main>
    </div>
  );
}
