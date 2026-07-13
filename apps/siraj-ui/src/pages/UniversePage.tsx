import { useEffect, useMemo, useState } from "react";
import { Target } from "lucide-react";
import { Card, PageHeader, SectionLabel, SignalPill } from "../components/ui";
import { api, todayIso } from "../services/api";

export default function UniversePage() {
  const [universe, setUniverse] = useState<{ sectors: Record<string, string[]>; total: number } | null>(null);
  const [date, setDate] = useState(todayIso());
  const [signals, setSignals] = useState<Record<string, unknown> | null>(null);
  const [sector, setSector] = useState("");

  useEffect(() => {
    api.universe().then((u) => setUniverse({ sectors: u.sectors, total: u.total }));
  }, []);

  useEffect(() => {
    api.signals(date).then(setSignals);
  }, [date]);

  const sectors = useMemo(() => Object.keys(universe?.sectors || {}).sort(), [universe]);
  const rows = useMemo(() => {
    const cands = ((signals?.candidates as Record<string, unknown>[]) || []) as Record<string, unknown>[];
    return cands.filter((r) => !sector || r.sector === sector);
  }, [signals, sector]);

  return (
    <>
      <PageHeader
        title="Universe & Signals"
        description={`${universe?.total ?? "—"} halal tickers · filter by sector · today's BUY/WATCH board`}
      />

      <div className="space-y-6">
        <Card className="flex flex-wrap gap-3 items-center">
          <input
            type="date"
            value={date}
            onChange={(e) => setDate(e.target.value)}
            className="bg-[var(--bg)] border border-[var(--border)] rounded-lg px-2 py-1.5 text-sm"
          />
          <select
            value={sector}
            onChange={(e) => setSector(e.target.value)}
            className="bg-[var(--bg)] border border-[var(--border)] rounded-lg px-2 py-1.5 text-sm"
          >
            <option value="">All sectors</option>
            {sectors.map((s) => (
              <option key={s} value={s}>{s}</option>
            ))}
          </select>
          <span className="text-sm text-[var(--text-dim)] ml-auto">
            <span className="text-emerald-400 font-medium">{rows.filter((r) => r.phoenix_signal === "BUY").length} BUY</span>
            {" · "}
            <span className="text-amber-400 font-medium">{rows.filter((r) => r.phoenix_signal === "WATCH").length} WATCH</span>
          </span>
        </Card>

        <section>
          <SectionLabel>
            <Target className="w-4 h-4" /> Candidates
          </SectionLabel>
          {rows.length === 0 ? (
            <Card className="text-center text-[var(--text-dim)] py-12">No signals — run daily ops on Today</Card>
          ) : (
            <div className="overflow-x-auto rounded-xl border border-[var(--border)]">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-[var(--border)] bg-[var(--bg-card)] text-left text-xs uppercase tracking-wide text-[var(--text-dim)]">
                    <th className="p-3">Ticker</th>
                    <th className="p-3">Signal</th>
                    <th className="p-3">Score</th>
                    <th className="p-3">Sector</th>
                    <th className="p-3">Chase</th>
                  </tr>
                </thead>
                <tbody>
                  {rows.map((r) => (
                    <tr key={String(r.ticker)} className="border-b border-[var(--border)]/50 hover:bg-[var(--bg-card)]/50">
                      <td className="p-3 font-semibold">{String(r.ticker)}</td>
                      <td className="p-3"><SignalPill signal={r.phoenix_signal as string} /></td>
                      <td className="p-3 font-mono">{r.phoenix_score != null ? Number(r.phoenix_score).toFixed(1) : "—"}</td>
                      <td className="p-3 text-[var(--text-dim)]">{String(r.sector || "—")}</td>
                      <td className="p-3 capitalize text-[var(--text-dim)]">{String(r.chase_risk || "—")}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      </div>
    </>
  );
}
