import { NextResponse } from "next/server";
import { readJob, stopJob } from "@/app/lib/controlRunner";
import { getMyTradingSpaceRoot } from "@/app/lib/mtsRoot";

export const dynamic = "force-dynamic";

const NO_STORE = { "Cache-Control": "no-store, max-age=0" };

type Params = { params: Promise<{ id: string }> };

export async function POST(_req: Request, { params }: Params) {
  try {
    const { id } = await params;
    const root = getMyTradingSpaceRoot();
    const existing = readJob(root, id);
    if (!existing) {
      return NextResponse.json({ ok: false, error: "Job not found" }, { status: 404, headers: NO_STORE });
    }
    if (existing.status !== "running" && existing.status !== "queued") {
      return NextResponse.json(
        { ok: false, error: `Job is not running (${existing.status})` },
        { status: 409, headers: NO_STORE },
      );
    }
    const job = stopJob(root, id);
    return NextResponse.json({ ok: true, job }, { headers: NO_STORE });
  } catch (e) {
    return NextResponse.json(
      { ok: false, error: e instanceof Error ? e.message : "Stop failed" },
      { status: 500, headers: NO_STORE },
    );
  }
}
