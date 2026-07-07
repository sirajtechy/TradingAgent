import { NextResponse } from "next/server";
import { listJobs } from "@/app/lib/controlRunner";
import { getMyTradingSpaceRoot } from "@/app/lib/mtsRoot";

export const dynamic = "force-dynamic";

const NO_STORE = { "Cache-Control": "no-store, max-age=0" };

export async function GET() {
  try {
    const root = getMyTradingSpaceRoot();
    const jobs = listJobs(root, 20);
    return NextResponse.json({ ok: true, jobs }, { headers: NO_STORE });
  } catch (e) {
    return NextResponse.json(
      { ok: false, error: e instanceof Error ? e.message : "Jobs list failed" },
      { status: 500, headers: NO_STORE },
    );
  }
}
