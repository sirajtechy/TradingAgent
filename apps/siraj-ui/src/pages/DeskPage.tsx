import { useEffect, useState } from "react";
import { Activity, Target } from "lucide-react";
import { Card, PageHeader, SectionLabel, SignalPill } from "../components/ui";
import { api, todayIso } from "../services/api";

function regimeLightClass(light?: string) {
  if (light === "green") return "bg-emerald-500 shadow-emerald-500/50";
  if (light === "yellow") return "bg-amber-400 shadow-amber-400/50";
  if (light === "red") return "bg-red-500 shadow-red-500/50";
  return "bg-zinc-500";
}

export default function DeskPage() {
  const [date, setDate] = useState(todayIso());
  const [desk, setDesk] = useState<Record<string, unknown> | null>(null);

  useEffect(() => {
    api.desk(date).then(setDesk);
  }, [date]);

  const health = (desk?.health as Record<string, unknown>) || {};
  const regime = (health.regime as Record<string, unknown>) || {};
  const candidates = ((desk?.candidates as Record<string, unknown>)?.candidates as Record<string, unknown>[]) || [];
  const positions = desk?.positions as Record<string, unknown> | undefined;
  const journal = desk?.journal as Record<string, unknown> | undefined;

  return (
    <>
      <PageHeader title="Trading Desk" description="Action desk — candidates, positions, journal. Advisory only." />

      <div className="space-y-6">
        <Card>
          <input type="date" value={date} onChange={(e) => setDate(e.target.value)} className="bg-[var(--bg)] border border-[var(--border)] rounded-lg px-2 py-1.5 text-sm" />
        </Card>

        <section>
          <SectionLabel>
            <Activity className="w-4 h-4" /> Market health
          </SectionLabel>
          <div className="grid md:grid-cols-3 gap-4">
            <Card>
              <div className="flex items-center gap-3 mb-2">
                <div className={`w-4 h-4 rounded-full ${regimeLightClass(regime.light as string)}`} />
                <span className="font-semibold capitalize">{String(regime.state || "—").replace(/_/g, " ")}</span>
              </div>
              <div className="text-2xl font-bold">{String(regime.exposure_pct ?? "—")}%</div>
              <div className="text-xs text-[var(--text-dim)]">Exposure</div>
            </Card>
            <Card>
              <div className="text-xs text-[var(--text-dim)] uppercase">Open positions</div>
              <div className="text-2xl font-bold">{((positions?.open as unknown[]) || []).length}</div>
            </Card>
            <Card>
              <div className="text-xs text-[var(--text-dim)] uppercase">Closed trades</div>
              <div className="text-2xl font-bold">{((journal?.closed as unknown[]) || []).length}</div>
            </Card>
          </div>
        </section>

        <section>
          <SectionLabel>
            <Target className="w-4 h-4" /> Candidates
          </SectionLabel>
          <div className="overflow-x-auto rounded-xl border border-[var(--border)]">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-[var(--border)] bg-[var(--bg-card)] text-xs uppercase text-[var(--text-dim)]">
                  <th className="p-3 text-left">Ticker</th>
                  <th className="p-3">Signal</th>
                  <th className="p-3">Score</th>
                  <th className="p-3">Entry</th>
                  <th className="p-3">Stop</th>
                  <th className="p-3">Target</th>
                </tr>
              </thead>
              <tbody>
                {candidates.map((r) => (
                  <tr key={String(r.ticker)} className="border-b border-[var(--border)]/50 hover:bg-[var(--bg-card)]/50">
                    <td className="p-3 font-semibold">{String(r.ticker)}</td>
                    <td className="p-3"><SignalPill signal={r.phoenix_signal as string} /></td>
                    <td className="p-3 font-mono">{r.phoenix_score != null ? Number(r.phoenix_score).toFixed(1) : "—"}</td>
                    <td className="p-3 font-mono">{r.entry_price != null ? Number(r.entry_price).toFixed(2) : "—"}</td>
                    <td className="p-3 font-mono">{r.stop_price != null ? Number(r.stop_price).toFixed(2) : "—"}</td>
                    <td className="p-3 font-mono">{r.target_price != null ? Number(r.target_price).toFixed(2) : "—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      </div>
    </>
  );
}
