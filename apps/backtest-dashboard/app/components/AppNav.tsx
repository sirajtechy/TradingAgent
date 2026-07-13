"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { BarChart3, Compass, LayoutDashboard, Zap } from "lucide-react";

/**
 * Single shared top-level nav, used by every layout so the four destinations
 * never drift out of sync with each other again.
 *
 * Backtest Lab is first and default home — precision/recall is the question
 * that gates everything else. Trading Desk is the daily action surface.
 * Command Center runs things. Deep Dive is every debug/niche tool, one link.
 *
 * Intentionally NOT here: "Overview" (redundant with Trading Desk's
 * candidates) and "Backtest Simulator" (a $200k hypothetical allocation
 * tool, unrelated to the strategy-precision work everything else is about —
 * still reachable at /research/portfolio, just not advertised in primary nav).
 */
export const APP_NAV = [
  { href: "/backtest-lab", label: "Backtest Lab", icon: BarChart3, exact: false },
  { href: "/desk", label: "Trading Desk", icon: LayoutDashboard, exact: true },
  { href: "/research/console", label: "Command Center", icon: Zap, exact: false },
  { href: "/research/analyze", label: "Deep Dive", icon: Compass, exact: false },
] as const;

export function AppNav() {
  const pathname = usePathname();

  return (
    <nav className="flex-1 p-2 space-y-0.5">
      {APP_NAV.map(({ href, label, icon: Icon, exact }) => {
        const active = exact ? pathname === href : pathname === href || pathname.startsWith(`${href}/`);
        return (
          <Link
            key={href}
            href={href}
            className={`flex items-center gap-2 px-3 py-2 rounded-lg text-sm transition-colors ${
              active
                ? "bg-emerald-500/15 text-emerald-300 font-medium"
                : "text-[var(--text-dim)] hover:bg-[var(--bg)] hover:text-[var(--text)]"
            }`}
          >
            <Icon className="w-4 h-4 shrink-0" />
            {label}
          </Link>
        );
      })}
    </nav>
  );
}
