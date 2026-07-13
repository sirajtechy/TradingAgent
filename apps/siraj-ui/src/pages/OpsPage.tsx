import { useEffect, useState } from "react";
import { Loader2, RefreshCw, Settings2 } from "lucide-react";
import { BtnPrimary, Card, PageHeader, SectionLabel } from "../components/ui";
import { api, type Job } from "../services/api";

export default function OpsPage() {
  const [jobs, setJobs] = useState<Job[]>([]);
  const [steps, setSteps] = useState<{ id: string; label: string }[]>([]);
  const [runs, setRuns] = useState<Record<string, unknown>[]>([]);
  const [syncing, setSyncing] = useState(false);

  const refresh = () => {
    api.jobs().then((d) => setJobs(d.jobs));
    api.backtestRuns({ limit: 20 }).then((d) => setRuns(d.runs as unknown as Record<string, unknown>[]));
  };

  useEffect(() => {
    refresh();
    api.opsSteps().then((d) => setSteps(d.steps));
    const t = setInterval(refresh, 5000);
    return () => clearInterval(t);
  }, []);

  return (
    <>
      <PageHeader
        title="Ops & Jobs"
        description="Pipeline steps, job history, backtest registry."
        actions={
          <BtnPrimary
            onClick={() => {
              setSyncing(true);
              api.registrySync().finally(() => {
                setSyncing(false);
                refresh();
              });
            }}
          >
            {syncing ? <Loader2 className="w-4 h-4 animate-spin" /> : <RefreshCw className="w-4 h-4" />}
            Sync registry
          </BtnPrimary>
        }
      />

      <div className="space-y-6">
        <section>
          <SectionLabel>
            <Settings2 className="w-4 h-4" /> Daily pipeline gates
          </SectionLabel>
          <Card>
            <ol className="text-sm space-y-1 list-decimal list-inside text-[var(--text-dim)]">
              {steps.map((s) => (
                <li key={s.id} className="text-[var(--text)]">{s.label}</li>
              ))}
            </ol>
          </Card>
        </section>

        <section>
          <SectionLabel>Recent jobs</SectionLabel>
          <div className="overflow-x-auto rounded-xl border border-[var(--border)]">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-[var(--border)] bg-[var(--bg-card)] text-xs uppercase text-[var(--text-dim)]">
                  <th className="p-3 text-left">Job</th>
                  <th className="p-3">Status</th>
                  <th className="p-3">Step</th>
                </tr>
              </thead>
              <tbody>
                {jobs.map((j) => (
                  <tr key={j.id} className="border-b border-[var(--border)]/50">
                    <td className="p-3">{j.title}</td>
                    <td className="p-3 capitalize">{j.status}</td>
                    <td className="p-3 text-[var(--text-dim)]">{j.current_step || "—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>

        <section>
          <SectionLabel>Backtest registry</SectionLabel>
          <div className="overflow-x-auto rounded-xl border border-[var(--border)]">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-[var(--border)] bg-[var(--bg-card)] text-xs uppercase text-[var(--text-dim)]">
                  <th className="p-3 text-left">Date</th>
                  <th className="p-3">Type</th>
                  <th className="p-3">Tickers</th>
                  <th className="p-3">Tech TP</th>
                  <th className="p-3">Tech FP</th>
                </tr>
              </thead>
              <tbody>
                {runs.map((r) => (
                  <tr key={String(r.run_key)} className="border-b border-[var(--border)]/50">
                    <td className="p-3">{String(r.signal_date)}</td>
                    <td className="p-3">{String(r.run_type)}</td>
                    <td className="p-3">{String(r.ticker_count)}</td>
                    <td className="p-3 text-emerald-400">{String(r.technical_tp ?? "—")}</td>
                    <td className="p-3 text-orange-300">{String(r.technical_fp ?? "—")}</td>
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
