import { useCallback, useEffect, useMemo, useState } from "react";
import { CheckCircle2, Grid3X3, Loader2, Play, RefreshCw, Square, Terminal } from "lucide-react";
import { api, type Job, todayIso } from "../services/api";
import { BACKTEST_PROFILES } from "../lib/agentLabels";
import { BtnDanger, BtnPrimary, Card } from "./ui";

const STAGES = [
  { id: "spec_validate", label: "Spec validate", match: /spec_validate|Gate C:/i },
  { id: "ops_health", label: "Ops health", match: /ops_health|Gate B:/i },
  { id: "backtest", label: "Parallel backtest", match: /backtest|Gate D:|sector pilots/i },
  { id: "registry_sync", label: "Registry sync", match: /registry|Gate E:/i },
  { id: "buy_brief", label: "Buy brief", match: /buy_brief|Gate F:/i },
  { id: "chief", label: "Chief summary", match: /chief|Gate G:/i },
  { id: "desk_build", label: "Desk build", match: /desk_build|desk build/i },
  { id: "done", label: "Complete", match: /Done\.|done/i },
];

function stageStatus(log: string, match: RegExp, status: string): "pending" | "active" | "done" {
  if (!log || !match.test(log)) return "pending";
  const idx = log.search(match);
  const after = log.slice(idx + 1);
  const next = STAGES.find((s) => s.id !== "done" && after.search(s.match) >= 0 && s.match.source !== match.source);
  if (next) return "done";
  if (status === "running") return "active";
  return status === "success" ? "done" : "active";
}

type Props = {
  mode: "daily" | "backtest" | "sector";
  date: string;
  sector?: string;
  profile: string;
  onComplete?: () => void;
  compact?: boolean;
};

export default function JobPanel({ mode, date, sector, profile, onComplete, compact }: Props) {
  const [job, setJob] = useState<Job | null>(null);
  const [running, setRunning] = useState(false);
  const [err, setErr] = useState<string | null>(null);

  const poll = useCallback(
    (id: string) => {
      api.job(id).then((d) => {
        setJob(d.job);
        if (d.job.status === "running") return;
        setRunning(false);
        if (d.job.status === "success") onComplete?.();
      });
    },
    [onComplete],
  );

  useEffect(() => {
    if (!job?.id || job.status !== "running") return;
    poll(job.id);
    const t = setInterval(() => poll(job.id), 1500);
    return () => clearInterval(t);
  }, [job?.id, job?.status, poll]);

  const start = async () => {
    setErr(null);
    setRunning(true);
    try {
      let d;
      if (mode === "daily") d = await api.startDaily(date || todayIso(), profile);
      else if (mode === "sector" && sector) d = await api.startSectorBacktest(date || todayIso(), sector, profile);
      else d = await api.startBacktest(date || todayIso(), profile);
      setJob(d.job);
    } catch (e) {
      setErr(e instanceof Error ? e.message : "Failed");
      setRunning(false);
    }
  };

  const stop = async () => {
    if (!job?.id) return;
    const d = await api.stopJob(job.id);
    setJob(d.job);
    setRunning(false);
  };

  const prog = job?.progress;
  const title =
    mode === "daily"
      ? "Daily ops (backtest + desk)"
      : mode === "sector"
        ? `Sector backtest · ${sector}`
        : "Parallel universe backtest";

  return (
    <Card className={`border-indigo-500/30 bg-indigo-500/5 ${compact ? "p-4" : ""}`}>
      <div className="flex flex-wrap items-center justify-between gap-3 mb-3">
        <div className="flex items-center gap-2 text-sm font-semibold">
          <Terminal size={16} className="text-indigo-300" />
          {title}
        </div>
        <div className="flex gap-2">
          <BtnPrimary onClick={start} disabled={running || (mode === "sector" && !sector)}>
            {running ? <Loader2 size={16} className="animate-spin" /> : <Play size={16} />}
            {running ? "Running…" : "Run from UI"}
          </BtnPrimary>
          {running && job && (
            <BtnDanger onClick={stop}>
              <Square size={14} fill="currentColor" /> Stop
            </BtnDanger>
          )}
        </div>
      </div>

      {err && <div className="text-sm text-red-300 mb-2">{err}</div>}

      {(job || running) && (
        <div className="border-t border-indigo-500/20 pt-3 space-y-3">
          {prog && (prog.total_sectors || prog.tickers_merged) && (
            <div className="space-y-2">
              {prog.total_sectors != null && (
                <div>
                  <div className="flex justify-between text-[10px] text-[var(--text-dim)] mb-1">
                    <span>Sectors complete</span>
                    <span>
                      {prog.sectors_done ?? 0} / {prog.total_sectors}
                      {prog.sector_pct != null ? ` (${prog.sector_pct}%)` : ""}
                    </span>
                  </div>
                  <div className="h-2 rounded-full bg-black/40 overflow-hidden">
                    <div
                      className="h-full bg-indigo-500 transition-all duration-500"
                      style={{ width: `${prog.sector_pct ?? 0}%` }}
                    />
                  </div>
                  {prog.sector_names_done && prog.sector_names_done.length > 0 && (
                    <div className="flex flex-wrap gap-1 mt-1.5">
                      {prog.sector_names_done.slice(-8).map((s) => (
                        <span key={s} className="text-[9px] px-1.5 py-0.5 rounded bg-emerald-500/10 text-emerald-300 border border-emerald-500/20">
                          ✓ {s}
                        </span>
                      ))}
                    </div>
                  )}
                </div>
              )}
              {prog.tickers_merged != null && (
                <div className="text-xs text-emerald-300">
                  Merged {prog.tickers_merged.toLocaleString()} tickers
                </div>
              )}
            </div>
          )}

          <div className="flex flex-wrap gap-1.5">
            {STAGES.map((s) => {
              const st = stageStatus(job?.log_tail ?? "", s.match, job?.status ?? "");
              const cls =
                st === "done"
                  ? "border-emerald-500/40 bg-emerald-500/10 text-emerald-300"
                  : st === "active"
                    ? "border-sky-500/50 bg-sky-500/10 text-sky-200"
                    : "border-[var(--border)] text-[var(--text-dim)]";
              return (
                <span key={s.id} className={`inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-[10px] ${cls}`}>
                  {st === "active" && <Loader2 size={10} className="animate-spin" />}
                  {st === "done" && <CheckCircle2 size={10} />}
                  {s.label}
                </span>
              );
            })}
          </div>
          {job?.log_tail && (
            <pre className="text-[10px] font-mono text-emerald-100/80 max-h-48 overflow-auto whitespace-pre-wrap bg-black/40 rounded-lg p-3 border border-[var(--border)]">
              {job.log_tail}
            </pre>
          )}
        </div>
      )}
    </Card>
  );
}
