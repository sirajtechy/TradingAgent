import { NextResponse } from "next/server";
import fs from "fs";
import path from "path";
import { getMyTradingSpaceRoot } from "@/app/lib/mtsRoot";

export const dynamic = "force-dynamic";

const PNL_REL = path.join("data", "output", "trading_runs", "pnl");
const RUN_HINT = "./bin/mts pnl --from YYYY-MM-DD --to YYYY-MM-DD";

/** Resolve the report file: ?file=<name> under pnl/, else latest.json pointer, else newest trade_outcomes_*.json. */
function resolveReport(root: string, requested: string | null): string | null {
  const dir = path.join(root, PNL_REL);
  if (!fs.existsSync(dir)) return null;

  if (requested) {
    const safe = path.basename(requested);
    if (!/^trade_outcomes_.*\.json$/.test(safe)) return null;
    const p = path.join(dir, safe);
    return fs.existsSync(p) ? p : null;
  }

  const pointer = path.join(dir, "latest.json");
  if (fs.existsSync(pointer)) {
    try {
      const { latest } = JSON.parse(fs.readFileSync(pointer, "utf-8")) as { latest?: string };
      if (latest) {
        const p = path.isAbsolute(latest) ? latest : path.join(root, latest);
        if (fs.existsSync(p)) return p;
      }
    } catch {
      /* fall through to directory scan */
    }
  }

  const candidates = fs
    .readdirSync(dir)
    .filter((f) => /^trade_outcomes_.*\.json$/.test(f))
    .map((f) => ({ f, m: fs.statSync(path.join(dir, f)).mtimeMs }))
    .sort((a, b) => b.m - a.m);
  return candidates.length ? path.join(dir, candidates[0].f) : null;
}

export async function GET(req: Request) {
  try {
    const root = getMyTradingSpaceRoot();
    const url = new URL(req.url);
    const reportPath = resolveReport(root, url.searchParams.get("file"));
    const dir = path.join(root, PNL_REL);
    const available = fs.existsSync(dir)
      ? fs
          .readdirSync(dir)
          .filter((f) => /^trade_outcomes_.*\.json$/.test(f))
          .sort()
          .reverse()
      : [];

    if (!reportPath) {
      return NextResponse.json(
        {
          ok: false,
          error: `No trade simulation report yet. Run: ${RUN_HINT}`,
          expectedPath: PNL_REL.replace(/\\/g, "/"),
          available,
        },
        { status: 404, headers: { "Cache-Control": "no-store" } },
      );
    }

    const doc = JSON.parse(fs.readFileSync(reportPath, "utf-8"));
    return NextResponse.json(
      {
        ok: true,
        reportPath: path.relative(root, reportPath).replace(/\\/g, "/"),
        available,
        ...doc,
      },
      { headers: { "Cache-Control": "no-store" } },
    );
  } catch (e) {
    return NextResponse.json(
      { ok: false, error: e instanceof Error ? e.message : "Failed to load P&L report" },
      { status: 500 },
    );
  }
}
