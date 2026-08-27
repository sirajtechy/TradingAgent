import { NextResponse } from "next/server";
import { execFileSync } from "child_process";
import path from "path";
import { parseCliJson } from "@/app/lib/cliJson";
import { getMyTradingSpaceRoot } from "@/app/lib/mtsRoot";

export const dynamic = "force-dynamic";

const VALID_TIERS = new Set(["phoenix_buy", "phoenix_buy_watch", "technical_bullish"]);
const VALID_CLASSIFICATIONS = new Set(["tp", "fp", "fn", "tn"]);

export async function GET(req: Request) {
  try {
    const root = getMyTradingSpaceRoot();
    const url = new URL(req.url);
    const tier = url.searchParams.get("tier") || "phoenix_buy";
    const classification = url.searchParams.get("classification");
    const date = url.searchParams.get("date");
    const limit = url.searchParams.get("limit") || "500";

    if (!VALID_TIERS.has(tier)) {
      return NextResponse.json({ ok: false, error: `Invalid tier: ${tier}` }, { status: 400 });
    }
    if (classification && !VALID_CLASSIFICATIONS.has(classification)) {
      return NextResponse.json({ ok: false, error: `Invalid classification: ${classification}` }, { status: 400 });
    }

    const mts = path.join(root, "bin", "mts");
    const args = ["desk", "lake-tickers", "--tier", tier, "--limit", limit];
    if (classification) args.push("--classification", classification);
    if (date) args.push("--date", date);

    const out = execFileSync(mts, args, {
      cwd: root,
      encoding: "utf-8",
      timeout: 60_000,
      env: { ...process.env, PYTHONPATH: root },
    });
    const doc = parseCliJson(out);
    return NextResponse.json(doc, { headers: { "Cache-Control": "no-store" } });
  } catch (e) {
    return NextResponse.json(
      { ok: false, error: e instanceof Error ? e.message : "Lake ticker breakdown failed" },
      { status: 500 },
    );
  }
}
