import fs from "fs";
import path from "path";
import { NextResponse } from "next/server";
import { NO_STORE } from "@/app/lib/backtestRegistry";
import { getMyTradingSpaceRoot } from "@/app/lib/mtsRoot";

export const dynamic = "force-dynamic";

/** Serve eligible_stocks_export.json for a backtest run directory. */
export async function GET(req: Request) {
  try {
    const url = new URL(req.url);
    const run = url.searchParams.get("run");
    if (!run) {
      return NextResponse.json(
        { ok: false, error: "Missing ?run= path to master_pilot.json or run directory" },
        { status: 400, headers: NO_STORE },
      );
    }

    const root = getMyTradingSpaceRoot();
    let runDir = run.replace(/\\/g, "/");
    if (runDir.endsWith("master_pilot.json")) {
      runDir = path.dirname(runDir);
    }

    const exportPath = path.join(root, runDir, "eligible_stocks_export.json");
    if (!fs.existsSync(exportPath)) {
      return NextResponse.json(
        {
          ok: false,
          error: "eligible_stocks_export.json not found — run export_eligible_backtest.py on this run",
          expected: exportPath,
        },
        { status: 404, headers: NO_STORE },
      );
    }

    const doc = JSON.parse(fs.readFileSync(exportPath, "utf-8"));
    return NextResponse.json({ ok: true, run: runDir, ...doc }, { headers: NO_STORE });
  } catch (e) {
    return NextResponse.json(
      { ok: false, error: e instanceof Error ? e.message : "Eligible export load failed" },
      { status: 500, headers: NO_STORE },
    );
  }
}
