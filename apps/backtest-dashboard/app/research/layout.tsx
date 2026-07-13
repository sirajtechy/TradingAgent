"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { Crosshair, Crown, Microscope, ShieldCheck, ShoppingCart, Table2 } from "lucide-react";
import { AppNav } from "../components/AppNav";

// Everything here is a debug / niche deep-dive tool, not a daily destination —
// Trading Desk, Backtest Lab, and Command Center (in AppNav above) cover the
// actual daily workflow. "Overview" and "Backtest Simulator" (the $200k
// hypothetical allocation tool) were removed entirely: Overview duplicated
// Trading Desk's candidates with staler data, and Backtest Simulator has
// nothing to do with the strategy-precision work everything else here is
// about. Backtest Simulator is still reachable directly at /research/portfolio
// if needed — just not advertised.
const DEEP_DIVE_TOOLS = [
  { href: "/research/chief", label: "Chief of Staff", icon: Crown },
  { href: "/research/phoenix", label: "Phoenix pilot", icon: Table2 },
  { href: "/research/analyze", label: "Deep analyze", icon: Microscope, exact: true },
  { href: "/research/analyze/watchlist", label: "BUY/WATCH dive", icon: ShoppingCart },
  { href: "/research/signals", label: "Signals export", icon: Crosshair },
  { href: "/research/backtests/verify", label: "Polygon verify", icon: ShieldCheck },
];

export default function ResearchLayout({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();

  return (
    <div className="flex min-h-screen bg-[var(--bg)] text-[var(--text)]">
      <aside className="w-56 shrink-0 border-r border-[var(--border)] bg-[var(--bg-card)] flex flex-col">
        <div className="p-4 border-b border-[var(--border)]">
          <div className="flex items-center gap-2">
            <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-emerald-500 to-indigo-600 flex items-center justify-center text-white font-bold text-sm">
              R
            </div>
            <div>
              <div className="font-semibold text-sm">MyTradingSpace</div>
              <div className="text-[10px] text-[var(--text-dim)]">Deep Dive tools</div>
            </div>
          </div>
        </div>
        <AppNav />
        <div className="px-3 pt-2 pb-1 text-[10px] font-semibold uppercase tracking-wider text-[var(--text-dim)]/70">
          Deep Dive tools
        </div>
        <nav className="p-2 space-y-0.5">
          {DEEP_DIVE_TOOLS.map((item) => {
            const active = item.exact
              ? pathname === item.href
              : pathname === item.href || pathname.startsWith(`${item.href}/`);
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`flex items-center gap-3 px-3 py-2 rounded-lg text-sm transition-colors ${
                  active
                    ? "bg-emerald-500/10 text-emerald-300"
                    : "text-[var(--text-dim)] hover:text-[var(--text)] hover:bg-[var(--bg)]"
                }`}
              >
                <item.icon size={16} className={active ? "text-emerald-400" : undefined} />
                {item.label}
              </Link>
            );
          })}
        </nav>
      </aside>
      <main className="flex-1 overflow-y-auto">{children}</main>
    </div>
  );
}
