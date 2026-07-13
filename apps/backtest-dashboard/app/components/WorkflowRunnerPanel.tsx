"use client";

import Link from "next/link";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Loader2,
  Play,
  Square,
  Terminal,
  XCircle,
} from "lucide-react";

type JobStatus = "queued" | "running" | "success" | "failed" | "cancelled";

type ResultLink = { label: string; href: string };

type Job = {
  id: string;
  workflowId: string;
  title: string;
  status: JobStatus;
  command: string;
  startedAt: string;
  finishedAt?: string;
  exitCode?: number | null;
  logTail?: string;
  resultLinks: ResultLink[];
  error?: string;
};

type StageDef = { id: string; label: string; match: RegExp };

const DAILY_OPS_STAGES: StageDef[] = [
  { id: "gate_c", label: "Spec validate", match: /Gate C:/i },
  { id: "gate_b", label: "Ops health", match: /Gate B:/i },
  { id: "gate_d", label: "Daily backtest", match: /Gate D:/i },
  { id: "gate_e", label: "Registry sync", match: /Gate E:/i },
  { id: "gate_f", label: "Buy brief", match: /Gate F:/i },
  { id: "gate_g", label: "Chief summary", match: /Gate G:/i },
  { id: "desk", label: "Desk build", match: /desk build|Building desk|market_health/i },
  { id: "done", label: "Complete", match: /==> Done\.|Exit code 0/i },
];

function todayIso(): string {
  return new Date().toISOString().slice(0, 10);
}

function stageStatus(log: string, stage: StageDef, jobStatus: JobStatus): "pending" | "active" | "done" {
  if (!log) return "pending";
  const idx = log.search(stage.match);
  if (idx < 0) return "pending";
  const after = log.slice(idx + 1);
  const nextStage = DAILY_OPS_STAGES.find((s) => s.id !== stage.id && after.search(s.match) >= 0);
  if (nextStage) return "done";
  if (jobStatus === "running") return "active";
  return jobStatus === "success" ? "done" : "active";
}

function StagePill({
  label,
  status,
}: {
  label: string;
  status: "pending" | "active" | "done";
}) {
  const cls =
    status === "done"
      ? "border-emerald-500/40 bg-emerald-500/10 text-emerald-300"
      : status === "active"
        ? "border-sky-500/50 bg-sky-500/10 text-sky-200 ring-1 ring-sky-500/30"
        : "border-[var(--border)] text-[var(--text-dim)]";
  return (
    <span className={`inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-[10px] ${cls}`}>
      {status === "active" && <Loader2 size={10} className="animate-spin" />}
      {status === "done" && <CheckCircle2 size={10} />}
      {label}
    </span>
  );
}

type Props = {
  workflowId: string;
  title?: string;
  description?: string;
  defaultDate?: string;
  compact?: boolean;
  /** Hide the date picker for workflows that don't take a date param (e.g. a
   *  fixed multi-year campaign) — showing it would be a confusing no-op control. */
  hideDate?: boolean;
  onSuccess?: () => void;
};

export function WorkflowRunnerPanel({
  workflowId,
  title = "Run daily backtest",
  description = "Runs the same pipeline as scripts/autonomous_daily.sh with live logs.",
  defaultDate,
  compact = false,
  hideDate = false,
  onSuccess,
}: Props) {
  const [date, setDate] = useState(defaultDate ?? todayIso());
  const [job, setJob] = useState<Job | null>(null);
  const [running, setRunning] = useState(false);
  const [stopping, setStopping] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [expanded, setExpanded] = useState(!compact);
  const logRef = useRef<HTMLPreElement>(null);
  const successHandled = useRef(false);

  const pollJob = useCallback((jobId: string) => {
    fetch(`/api/control/jobs/${jobId}`)
      .then((r) => r.json())
      .then((d) => {
        if (!d.job) return;
        const j = d.job as Job;
        setJob(j);
        if (j.status === "running") return;
        setRunning(false);
        setStopping(false);
        if (j.status === "success" && onSuccess && !successHandled.current) {
          successHandled.current = true;
          onSuccess();
        }
      })
      .catch(() => {});
  }, [onSuccess]);

  useEffect(() => {
    if (!job?.id || job.status !== "running") return;
    pollJob(job.id);
    const t = setInterval(() => pollJob(job.id), 1500);
    return () => clearInterval(t);
  }, [job?.id, job?.status, pollJob]);

  useEffect(() => {
    if (expanded && logRef.current) {
      logRef.current.scrollTop = logRef.current.scrollHeight;
    }
  }, [job?.logTail, expanded]);

  const stop = async () => {
    if (!job?.id) return;
    setStopping(true);
    setErr(null);
    try {
      const r = await fetch(`/api/control/jobs/${job.id}/stop`, { method: "POST" });
      const d = await r.json();
      if (!d.ok) throw new Error(d.error || "Stop failed");
      setJob(d.job as Job);
      setRunning(false);
    } catch (e) {
      setErr(e instanceof Error ? e.message : "Stop failed");
    } finally {
      setStopping(false);
    }
  };

  const run = async () => {
    setErr(null);
    setRunning(true);
    successHandled.current = false;
    try {
      const r = await fetch("/api/control/run", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ workflowId, params: { date } }),
      });
      const d = await r.json();
      if (!d.ok) throw new Error(d.error || "Failed to start");
      setJob(d.job as Job);
      setExpanded(true);
    } catch (e) {
      setRunning(false);
      setErr(e instanceof Error ? e.message : "Start failed");
    }
  };

  const stages = useMemo(() => {
    const log = job?.logTail ?? "";
    const status = job?.status ?? "queued";
    return DAILY_OPS_STAGES.map((s) => ({
      ...s,
      status: stageStatus(log, s, status),
    }));
  }, [job?.logTail, job?.status]);

  return (
    <section className="rounded-xl border border-indigo-500/30 bg-indigo-500/5 overflow-hidden">
      <div className="p-4 flex flex-wrap items-start justify-between gap-4">
        <div className="min-w-[200px] flex-1">
          <h2 className="text-sm font-semibold flex items-center gap-2">
            <Terminal size={16} className="text-indigo-300" />
            {title}
          </h2>
          <p className="text-xs text-[var(--text-dim)] mt-1 max-w-xl">{description}</p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          {!hideDate && (
            <input
              type="date"
              value={date}
              onChange={(e) => setDate(e.target.value)}
              disabled={running}
              className="bg-[var(--bg)] border border-[var(--border)] rounded-lg px-2 py-1.5 text-sm"
            />
          )}
          <button
            type="button"
            onClick={run}
            disabled={running}
            className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 px-4 py-2 text-sm font-medium text-white transition-colors"
          >
            {running ? <Loader2 size={16} className="animate-spin" /> : <Play size={16} />}
            {running ? "Running…" : "Run backtest"}
          </button>
          {running && job?.id && (
            <button
              type="button"
              onClick={stop}
              disabled={stopping}
              className="inline-flex items-center gap-2 rounded-lg bg-red-600/90 hover:bg-red-500 disabled:opacity-50 px-4 py-2 text-sm font-medium text-white transition-colors"
            >
              {stopping ? <Loader2 size={16} className="animate-spin" /> : <Square size={14} fill="currentColor" />}
              Stop
            </button>
          )}
          <Link
            href="/research/console"
            className="text-xs text-[var(--text-dim)] hover:text-white underline"
          >
            Command Center
          </Link>
        </div>
      </div>

      {err && (
        <div className="mx-4 mb-4 rounded-lg border border-red-500/40 bg-red-500/10 px-3 py-2 text-sm text-red-300">
          {err}
        </div>
      )}

      {(job || running) && (
        <div className="border-t border-indigo-500/20 bg-black/20">
          <div className="px-4 py-2 flex flex-wrap items-center gap-2">
            {job?.status === "running" && (
              <span className="text-xs text-sky-300 inline-flex items-center gap-1">
                <Loader2 size={12} className="animate-spin" /> In progress
              </span>
            )}
            {job?.status === "success" && (
              <span className="text-xs text-emerald-400 inline-flex items-center gap-1">
                <CheckCircle2 size={12} /> Completed
              </span>
            )}
            {job?.status === "failed" && (
              <span className="text-xs text-red-400 inline-flex items-center gap-1">
                <XCircle size={12} /> Failed{job.error ? `: ${job.error}` : ""}
              </span>
            )}
            {job?.status === "cancelled" && (
              <span className="text-xs text-amber-400 inline-flex items-center gap-1">
                <Square size={10} fill="currentColor" /> Stopped{job.error ? `: ${job.error}` : ""}
              </span>
            )}
            {stages.map((s) => (
              <StagePill key={s.id} label={s.label} status={s.status} />
            ))}
            <button
              type="button"
              onClick={() => setExpanded((v) => !v)}
              className="ml-auto text-xs text-[var(--text-dim)] hover:text-white inline-flex items-center gap-1"
            >
              {expanded ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
              {expanded ? "Hide logs" : "Show logs"}
            </button>
          </div>

          {expanded && (
            <div className="px-4 pb-4">
              {job?.command && (
                <code className="block text-[10px] text-[var(--text-dim)] mb-2 truncate">{job.command}</code>
              )}
              <pre
                ref={logRef}
                className="text-[11px] font-mono text-emerald-100/80 max-h-64 overflow-auto whitespace-pre-wrap bg-black/40 rounded-lg p-3 border border-[var(--border)]"
              >
                {job?.logTail || "(waiting for output…)"}
              </pre>
              {job?.status === "success" && job.resultLinks.length > 0 && (
                <div className="flex flex-wrap gap-2 mt-2">
                  {job.resultLinks.map((link) => (
                    <Link
                      key={link.href}
                      href={link.href}
                      className="text-xs rounded-lg bg-emerald-600/80 px-2 py-1 text-white hover:bg-emerald-500"
                    >
                      {link.label}
                    </Link>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>
      )}
    </section>
  );
}
