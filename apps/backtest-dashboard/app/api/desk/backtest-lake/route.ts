import { NextResponse } from "next/server";
import { execFileSync } from "child_process";
import path from "path";
import { parseCliJson } from "@/app/lib/cliJson";
import { getMyTradingSpaceRoot } from "@/app/lib/mtsRoot";

export const dynamic = "force-dynamic";

export async function GET() {
  try {
    const root = getMyTradingSpaceRoot();
    const mts = path.join(root, "bin", "mts");
    const out = execFileSync(mts, ["desk", "backtest-lake"], {
      cwd: root,
      encoding: "utf-8",
      timeout: 120_000,
      env: { ...process.env, PYTHONPATH: root },
    });
    const doc = parseCliJson(out);
    return NextResponse.json(doc, { headers: { "Cache-Control": "no-store" } });
  } catch (e) {
    return NextResponse.json(
      { ok: false, error: e instanceof Error ? e.message : "Backtest lake load failed" },
      { status: 500 },
    );
  }
}
