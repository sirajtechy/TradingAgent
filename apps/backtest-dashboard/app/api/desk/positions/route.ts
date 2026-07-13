import { NextResponse } from "next/server";
import { execFileSync } from "child_process";
import path from "path";
import { getMyTradingSpaceRoot } from "@/app/lib/mtsRoot";

export const dynamic = "force-dynamic";

function runDesk(root: string, args: string[]) {
  const mts = path.join(root, "bin", "mts");
  const out = execFileSync(mts, ["desk", "positions", ...args], {
    cwd: root,
    encoding: "utf-8",
    timeout: 60_000,
  });
  return JSON.parse(out);
}

export async function GET() {
  try {
    const root = getMyTradingSpaceRoot();
    const doc = runDesk(root, ["list"]);
    return NextResponse.json(doc, { headers: { "Cache-Control": "no-store" } });
  } catch (e) {
    return NextResponse.json(
      { ok: false, error: e instanceof Error ? e.message : "Positions load failed" },
      { status: 500 },
    );
  }
}

export async function POST(req: Request) {
  try {
    const root = getMyTradingSpaceRoot();
    const body = (await req.json()) as {
      action?: string;
      ticker?: string;
      shares?: number;
      entry?: number;
      stop?: number;
      target?: number;
      date?: string;
      thesis?: string;
      sector?: string;
      id?: string;
      exit?: number;
      reason?: string;
      notes?: string;
    };

    if (body.action === "close") {
      if (!body.id || body.exit == null) {
        return NextResponse.json({ ok: false, error: "id and exit required" }, { status: 400 });
      }
      const args = ["close", "--id", body.id, "--exit", String(body.exit)];
      if (body.reason) args.push("--reason", body.reason);
      if (body.notes) args.push("--notes", body.notes);
      const doc = runDesk(root, args);
      return NextResponse.json(doc, { status: doc.ok ? 200 : 400 });
    }

    if (!body.ticker || body.shares == null || body.entry == null) {
      return NextResponse.json(
        { ok: false, error: "ticker, shares, entry required" },
        { status: 400 },
      );
    }

    const args = [
      "open",
      "--ticker",
      body.ticker.toUpperCase(),
      "--shares",
      String(body.shares),
      "--entry",
      String(body.entry),
    ];
    if (body.stop != null) args.push("--stop", String(body.stop));
    if (body.target != null) args.push("--target", String(body.target));
    if (body.date) args.push("--date", body.date);
    if (body.thesis) args.push("--thesis", body.thesis);
    if (body.sector) args.push("--sector", body.sector);

    const doc = runDesk(root, args);
    return NextResponse.json(doc, { status: doc.ok ? 200 : 400 });
  } catch (e) {
    return NextResponse.json(
      { ok: false, error: e instanceof Error ? e.message : "Position action failed" },
      { status: 500 },
    );
  }
}
