import { NavLink, Outlet } from "react-router-dom";
import {
  Activity,
  Crosshair,
  FlaskConical,
  Grid3X3,
  Home,
  LayoutDashboard,
  Microscope,
  Settings2,
} from "lucide-react";

const NAV = [
  { to: "/", label: "Backtest Lab", icon: Grid3X3, color: "text-indigo-400", end: true },
  { to: "/today", label: "Today", icon: Home, color: "text-emerald-400" },
  { to: "/universe", label: "Universe & Signals", icon: Crosshair, color: "text-emerald-400" },
  { to: "/research", label: "Research", icon: Microscope, color: "text-indigo-400" },
  { to: "/desk", label: "Trading Desk", icon: LayoutDashboard, color: "text-amber-400" },
  { to: "/ops", label: "Ops & Jobs", icon: Settings2, color: "text-amber-400" },
];

export default function AppShell() {
  return (
    <div className="flex min-h-screen bg-[var(--bg)] text-[var(--text)]">
      <aside className="w-56 shrink-0 border-r border-[var(--border)] bg-[var(--bg-card)] flex flex-col">
        <div className="p-4 border-b border-[var(--border)]">
          <div className="flex items-center gap-2">
            <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-emerald-500 to-indigo-600 flex items-center justify-center text-white font-bold text-sm">
              S2
            </div>
            <div>
              <div className="font-semibold text-sm">Siraj 2.0</div>
              <div className="text-[10px] text-[var(--text-dim)]">MyTradingSpace</div>
            </div>
          </div>
        </div>
        <nav className="flex-1 p-2 space-y-0.5">
          {NAV.map(({ to, label, icon: Icon, color, end }) => (
            <NavLink
              key={to}
              to={to}
              end={end}
              className={({ isActive }) =>
                `flex items-center gap-3 px-3 py-2 rounded-lg text-sm transition-colors ${
                  isActive
                    ? "bg-emerald-500/10 text-emerald-300 font-medium"
                    : "text-[var(--text-dim)] hover:text-[var(--text)] hover:bg-[var(--bg)]"
                }`
              }
            >
              {({ isActive }) => (
                <>
                  <Icon size={16} className={isActive ? "text-emerald-400" : color} />
                  {label}
                </>
              )}
            </NavLink>
          ))}
        </nav>
        <div className="p-3 border-t border-[var(--border)] text-[10px] text-[var(--text-dim)] space-y-1">
          <div className="flex items-center gap-1">
            <FlaskConical size={10} className="text-emerald-400/70" />
            <code className="text-emerald-400/80">UI-driven backtest</code>
          </div>
          <div className="flex items-center gap-1">
            <Activity size={10} className="text-emerald-400/70" />
            <code className="text-emerald-400/80">./bin/mts siraj dev -b</code>
          </div>
          <p className="text-[10px] text-zinc-500 pt-1">
            v1 dashboard archived — use Backtest Lab for all backtesting.
          </p>
        </div>
      </aside>
      <main className="flex-1 overflow-y-auto">
        <div className="max-w-6xl mx-auto p-6">
          <Outlet />
        </div>
      </main>
    </div>
  );
}
