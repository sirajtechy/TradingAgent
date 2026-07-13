import fs from "fs";
import path from "path";
import { spawn, type ChildProcess } from "child_process";
import { randomUUID } from "crypto";
import { getMyTradingSpaceRoot } from "./mtsRoot";
import { registryCli } from "./backtestRegistry";
import type { ResultLink, WorkflowDef } from "./controlCatalog";

export type JobStatus = "queued" | "running" | "success" | "failed" | "cancelled";

export type ControlJob = {
  id: string;
  workflowId: string;
  title: string;
  params: Record<string, unknown>;
  status: JobStatus;
  command: string;
  startedAt: string;
  finishedAt?: string;
  exitCode?: number | null;
  pid?: number;
  logPath: string;
  logTail?: string;
  resultLinks: ResultLink[];
  error?: string;
};

const activeProcesses = new Map<string, ChildProcess>();

function killProcessTree(pid: number): void {
  try {
    if (process.platform === "win32") {
      process.kill(pid, "SIGTERM");
    } else {
      process.kill(-pid, "SIGTERM");
    }
  } catch {
    try {
      process.kill(pid, "SIGKILL");
    } catch {
      /* already exited */
    }
  }
}

function jobsDir(root: string): string {
  return path.join(root, "data", "output", ".mts", "control_jobs");
}

function jobPath(root: string, id: string): string {
  return path.join(jobsDir(root), `${id}.json`);
}

function logFilePath(root: string, id: string): string {
  return path.join(jobsDir(root), `${id}.log`);
}

export function resolvePython(root: string): string {
  const venv = path.join(root, ".venv", "bin", "python");
  if (fs.existsSync(venv)) return venv;
  return "python3";
}

function readTail(filePath: string, maxBytes = 8000): string {
  try {
    if (!fs.existsSync(filePath)) return "";
    const stat = fs.statSync(filePath);
    const size = stat.size;
    const start = Math.max(0, size - maxBytes);
    const fd = fs.openSync(filePath, "r");
    const buf = Buffer.alloc(size - start);
    fs.readSync(fd, buf, 0, buf.length, start);
    fs.closeSync(fd);
    return buf.toString("utf-8");
  } catch {
    return "";
  }
}

export function writeJob(root: string, job: ControlJob): void {
  const dir = jobsDir(root);
  fs.mkdirSync(dir, { recursive: true });
  fs.writeFileSync(jobPath(root, job.id), JSON.stringify(job, null, 2), "utf-8");
}

export function readJob(root: string, id: string): ControlJob | null {
  const p = jobPath(root, id);
  if (!fs.existsSync(p)) return null;
  try {
    const job = JSON.parse(fs.readFileSync(p, "utf-8")) as ControlJob;
    job.logTail = readTail(logFilePath(root, id));
    return job;
  } catch {
    return null;
  }
}

export function listJobs(root: string, limit = 20): ControlJob[] {
  const dir = jobsDir(root);
  if (!fs.existsSync(dir)) return [];
  return fs
    .readdirSync(dir)
    .filter((f) => f.endsWith(".json"))
    .map((f) => {
      try {
        const job = JSON.parse(fs.readFileSync(path.join(dir, f), "utf-8")) as ControlJob;
        job.logTail = readTail(logFilePath(root, job.id));
        return job;
      } catch {
        return null;
      }
    })
    .filter((j): j is ControlJob => j !== null)
    .sort((a, b) => (b.startedAt || "").localeCompare(a.startedAt || ""))
    .slice(0, limit);
}

function formatCommand(py: string, argv: string[], cwd: string): string {
  if (argv[0]?.endsWith(".py")) {
    return `${py} ${argv.join(" ")}`;
  }
  return `${py} ${argv.join(" ")}  # cwd=${cwd}`;
}

function parseIngestedRunKey(logText: string): string | null {
  const patterns = [
    /Registry ingested → (.+)/m,
    /backtest registry → (.+)/m,
    /--- backtest registry → (.+)/m,
  ];
  for (const re of patterns) {
    const m = logText.match(re);
    if (m) return m[1].trim();
  }
  return null;
}

function backtestResultLinks(runKey: string, existing: ResultLink[]): ResultLink[] {
  const viewLink: ResultLink = {
    label: "View run in Backtest Lab",
    href: `/backtest-lab?run=${encodeURIComponent(runKey)}`,
  };
  const rest = existing.filter((l) => !l.href.startsWith("/backtest-lab") && l.href !== "/research/backtests");
  return [viewLink, ...rest];
}

const BACKTEST_REGISTRY_WORKFLOW_IDS = new Set([
  "sector",
  "unified",
  "labeled_tickers",
  "daily",
  "daily_ops_full",
  "autonomous_daily",
  "backtest_sync",
]);

async function finalizeBacktestJob(root: string, id: string, workflow: WorkflowDef): Promise<void> {
  if (workflow.category !== "backtest" && !BACKTEST_REGISTRY_WORKFLOW_IDS.has(workflow.id)) return;
  try {
    await registryCli("sync");
  } catch {
    /* registry sync is best-effort; pilot may have already ingested */
  }
  const logPath = logFilePath(root, id);
  const runKey = parseIngestedRunKey(readTail(logPath, 12000));
  const finished = readJob(root, id);
  if (!finished) return;
  if (runKey) {
    finished.resultLinks = backtestResultLinks(runKey, finished.resultLinks);
  }
  writeJob(root, finished);
}

export function stopJob(root: string, id: string): ControlJob | null {
  const job = readJob(root, id);
  if (!job) return null;
  if (job.status !== "running" && job.status !== "queued") return job;

  const proc = activeProcesses.get(id);
  const pid = proc?.pid ?? job.pid;
  if (pid) killProcessTree(pid);
  proc?.kill("SIGKILL");

  job.status = "cancelled";
  job.finishedAt = new Date().toISOString();
  job.error = "Stopped by user";
  job.exitCode = null;
  writeJob(root, job);

  try {
    fs.appendFileSync(
      logFilePath(root, id),
      `\n[${new Date().toISOString()}] Stopped by user\n`,
      "utf-8",
    );
  } catch {
    /* ignore */
  }

  activeProcesses.delete(id);
  return readJob(root, id);
}

export function startJob(
  workflow: WorkflowDef,
  params: Record<string, unknown>,
): ControlJob {
  const root = getMyTradingSpaceRoot();
  const id = randomUUID().slice(0, 12);
  const py = resolvePython(root);
  const built = workflow.buildCommand(params, root);
  const cwd = built.cwd || root;

  let spawnCmd: string;
  let spawnArgs: string[];
  let commandLabel: string;

  if (built.shellCommand) {
    spawnCmd = "bash";
    spawnArgs = ["-lc", built.shellCommand];
    commandLabel = built.shellCommand;
  } else if (built.argv[0]?.endsWith(".sh")) {
    spawnCmd = "bash";
    spawnArgs = built.argv;
    commandLabel = `bash ${built.argv.join(" ")}`;
  } else if (built.argv[0]?.endsWith(".py")) {
    spawnCmd = py;
    spawnArgs = built.argv;
    commandLabel = formatCommand(py, built.argv, cwd);
  } else {
    spawnCmd = py;
    spawnArgs = built.argv;
    commandLabel = formatCommand(py, built.argv, cwd);
  }

  const logPath = logFilePath(root, id);
  fs.mkdirSync(jobsDir(root), { recursive: true });
  fs.writeFileSync(logPath, `[${new Date().toISOString()}] Starting ${workflow.id}\n`, "utf-8");

  const job: ControlJob = {
    id,
    workflowId: workflow.id,
    title: workflow.title,
    params,
    status: "running",
    command: commandLabel,
    startedAt: new Date().toISOString(),
    logPath: path.relative(root, logPath).replace(/\\/g, "/"),
    resultLinks: workflow.resultLinks(params),
  };
  writeJob(root, job);

  const logStream = fs.createWriteStream(logPath, { flags: "a" });
  const proc = spawn(spawnCmd, spawnArgs, {
    cwd,
    env: { ...process.env, PYTHONPATH: root, PYTHONUNBUFFERED: "1" },
    stdio: ["ignore", "pipe", "pipe"],
    detached: process.platform !== "win32",
  });

  proc.stdout?.on("data", (chunk: Buffer) => logStream.write(chunk));
  proc.stderr?.on("data", (chunk: Buffer) => logStream.write(chunk));

  if (proc.pid) {
    job.pid = proc.pid;
    writeJob(root, job);
  }

  proc.on("error", (err) => {
    logStream.write(`\n[spawn error] ${err.message}\n`);
    logStream.end();
    const failed = readJob(root, id);
    if (failed) {
      failed.status = "failed";
      failed.finishedAt = new Date().toISOString();
      failed.error = err.message;
      writeJob(root, failed);
    }
  });

  proc.on("close", (code) => {
    activeProcesses.delete(id);
    logStream.write(`\n[${new Date().toISOString()}] Exit code ${code}\n`);
    logStream.end();
    const finished = readJob(root, id);
    if (finished) {
      if (finished.status === "cancelled") return;
      finished.status = code === 0 ? "success" : "failed";
      finished.exitCode = code;
      finished.finishedAt = new Date().toISOString();
      if (code !== 0) finished.error = `Process exited with code ${code}`;
      writeJob(root, finished);
      if (code === 0) {
        void finalizeBacktestJob(root, id, workflow);
      }
    }
  });

  return job;
}

export function loadHalalSectors(root: string): { value: string; label: string }[] {
  const candidates = [
    path.join(root, "data", "halal_universe", "halal_sector_tickers.json"),
    path.join(root, "data", "input", "universe", "halal_sector_tickers.json"),
    path.join(root, "data", "input", "halal_universe", "halal_sector_tickers.json"),
  ];
  const file = candidates.find((p) => fs.existsSync(p));
  if (!file) return [];
  try {
    const doc = JSON.parse(fs.readFileSync(file, "utf-8")) as Record<string, unknown>;
    return Object.keys(doc)
      .sort()
      .map((k) => ({ value: k, label: k }));
  } catch {
    return [];
  }
}
