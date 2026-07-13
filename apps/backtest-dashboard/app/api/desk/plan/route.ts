import { NextResponse } from "next/server";
import { execFileSync } from "child_process";
import path from "path";
import { getMyTradingSpaceRoot } from "@/app/lib/mtsRoot";

export const dynamic = "force-dynamic";

export async function GET(req: Request) {
  try {
    const root = getMyTradingSpaceRoot();
    const url = new URL(req.url);
    const ticker = url.searchParams.get("ticker");
    const dateParam = url.searchParams.get("date");
    const account = url.searchParams.get("account");

    if (!ticker) {
      return NextResponse.json({ ok: false, error: "ticker required" }, { status: 400 });
    }

    const mts = path.join(root, "bin", "mts");
    const args = ["desk", "plan", "--ticker", ticker.toUpperCase()];
    if (dateParam) args.push("--date", dateParam);
    if (account) args.push("--account", account);

    const out = execFileSync(mts, args, { cwd: root, encoding: "utf-8", timeout: 60_000 });
    const doc = JSON.parse(out);
    return NextResponse.json(doc, {
      status: doc.ok ? 200 : 404,
      headers: { "Cache-Control": "no-store" },
    });
  } catch (e) {
    return NextResponse.json(
      { ok: false, error: e instanceof Error ? e.message : "Plan failed" },
      { status: 500 },
    );
  }
}
