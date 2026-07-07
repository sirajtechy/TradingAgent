import { NextResponse } from "next/server";
import fs from "fs";
import path from "path";
import { getMyTradingSpaceRoot } from "@/app/lib/mtsRoot";
import { findMasterPilot, researchDir } from "@/app/lib/masterPilot";

export const dynamic = "force-dynamic";

export async function GET(req: Request) {
  try {
    const root = getMyTradingSpaceRoot();
    const url = new URL(req.url);
    const dateParam = url.searchParams.get("date");

    const master = findMasterPilot(root, dateParam);
    const signalDate = master?.signalDate ?? dateParam ?? null;

    if (!signalDate) {
      return NextResponse.json(
        {
          ok: false,
          error: "No signal date. Run ./bin/mts daily first.",
        },
        { status: 404 },
      );
    }

    const dayDir = path.join(researchDir(root), signalDate);
    const summaryPath = path.join(dayDir, "chief_summary.json");
    const markdownPath = path.join(dayDir, "chief_brief_mobile.md");

    let doc: Record<string, unknown> | null = null;
    if (fs.existsSync(summaryPath)) {
      doc = JSON.parse(fs.readFileSync(summaryPath, "utf-8"));
    }

    if (!doc) {
      return NextResponse.json(
        {
          ok: false,
          signal_date: signalDate,
          error: `No chief summary for ${signalDate}. Run: python3 scripts/buy_brief_mobile.py chief --date ${signalDate}`,
          hint: "./bin/mts analyze --watchlist --fusion full --export-breakdown --date " + signalDate,
        },
        { status: 404 },
      );
    }

    let markdown: string | null = null;
    if (fs.existsSync(markdownPath)) {
      markdown = fs.readFileSync(markdownPath, "utf-8");
    }

    return NextResponse.json(
      {
        ...doc,
        ok: true,
        markdown,
        master_path: master ? path.relative(root, master.path).replace(/\\/g, "/") : null,
      },
      { headers: { "Cache-Control": "no-store" } },
    );
  } catch (e) {
    return NextResponse.json(
      { ok: false, error: e instanceof Error ? e.message : "Chief summary load failed" },
      { status: 500 },
    );
  }
}
