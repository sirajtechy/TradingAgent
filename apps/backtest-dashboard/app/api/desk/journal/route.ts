import { NextResponse } from "next/server";
import { execFileSync } from "child_process";
import path from "path";
import { getMyTradingSpaceRoot } from "@/app/lib/mtsRoot";

export const dynamic = "force-dynamic";

export async function GET() {
  try {
    const root = getMyTradingSpaceRoot();
    const mts = path.join(root, "bin", "mts");
    const out = execFileSync(mts, ["desk", "journal"], {
      cwd: root,
      encoding: "utf-8",
      timeout: 60_000,
    });
    const doc = JSON.parse(out);
    return NextResponse.json(doc, { headers: { "Cache-Control": "no-store" } });
  } catch (e) {
    return NextResponse.json(
      { ok: false, error: e instanceof Error ? e.message : "Journal load failed" },
      { status: 500 },
    );
  }
}
