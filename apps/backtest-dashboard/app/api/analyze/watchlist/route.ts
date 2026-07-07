import { NextResponse } from "next/server";
import { execFile } from "child_process";
import { promisify } from "util";
import fs from "fs";
import path from "path";
import { getMyTradingSpaceRoot } from "@/app/lib/mtsRoot";
import { findMasterPilot, loadWatchlistRows } from "@/app/lib/masterPilot";

export const dynamic = "force-dynamic";
export const maxDuration = 300;

const execFileAsync = promisify(execFile);
const DATE_RE = /^\d{4}-\d{2}-\d{2}$/;

function resolvePython(root: string): string {
  const venv = path.join(root, ".venv", "bin", "python");
  if (fs.existsSync(venv)) return venv;
  return "python3";
}

export async function GET(req: Request) {
  try {
    const root = getMyTradingSpaceRoot();
    const url = new URL(req.url);
    const dateParam = url.searchParams.get("date");
    const tradeFocus = url.searchParams.get("trade_focus") === "1";
    const allowed = new Set(
      (url.searchParams.get("signals") ?? "BUY,WATCH")
        .split(",")
        .map((s) => s.trim().toUpperCase())
        .filter(Boolean),
    );

    const master = findMasterPilot(root, dateParam);
    if (!master) {
      return NextResponse.json(
        {
          ok: false,
          error: "No master_pilot.json found. Run ./bin/mts daily or ./bin/mts unified first.",
        },
        { status: 404 },
      );
    }

    const tickers = loadWatchlistRows(root, master.path, master.signalDate, {
      tradeFocus,
      signals: allowed,
    });

    return NextResponse.json(
      {
        ok: true,
        as_of_date: master.signalDate,
        meta: {
          signal_date: master.signalDate,
          source_path: path.relative(root, master.path).replace(/\\/g, "/"),
          source_rel: master.rel,
          buy_count: tickers.filter((t) => t.phoenix_signal === "BUY").length,
          watch_count: tickers.filter((t) => t.phoenix_signal === "WATCH").length,
          total: tickers.length,
          analyzed_count: tickers.filter((t) => t.analyze_cached).length,
        },
        tickers,
      },
      { headers: { "Cache-Control": "no-store" } },
    );
  } catch (e) {
    return NextResponse.json(
      { ok: false, error: e instanceof Error ? e.message : "Failed to load watchlist" },
      { status: 500 },
    );
  }
}

export async function POST(req: Request) {
  try {
    const root = getMyTradingSpaceRoot();
    const body = (await req.json().catch(() => ({}))) as Record<string, unknown>;
    const dateParam = typeof body.date === "string" ? body.date : null;
    if (dateParam && !DATE_RE.test(dateParam)) {
      return NextResponse.json({ error: "Invalid date" }, { status: 400 });
    }

    const py = resolvePython(root);
    const args = [
      "-m",
      "pipelines",
      "analyze",
      "--watchlist",
      "--fusion",
      "full",
      "--export-breakdown",
      "--refresh-context",
    ];
    if (dateParam) args.push("--date", dateParam);
    if (body.trade_focus) args.push("--trade-focus");
    if (body.force) args.push("--force");
    if (typeof body.max_tickers === "number") {
      args.push("--max-tickers", String(body.max_tickers));
    }

    const { stdout } = await execFileAsync(py, args, {
      cwd: root,
      timeout: 280_000,
      maxBuffer: 32 * 1024 * 1024,
      env: { ...process.env, PYTHONPATH: root },
    });

    const doc = JSON.parse(stdout) as Record<string, unknown>;
    return NextResponse.json({ ok: true, doc }, { headers: { "Cache-Control": "no-store" } });
  } catch (e) {
    return NextResponse.json(
      { ok: false, error: e instanceof Error ? e.message : "Watchlist batch failed" },
      { status: 500 },
    );
  }
}
