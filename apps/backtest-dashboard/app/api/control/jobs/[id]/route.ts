import { NextResponse } from "next/server";
import { readJob } from "@/app/lib/controlRunner";
import { getMyTradingSpaceRoot } from "@/app/lib/mtsRoot";

export const dynamic = "force-dynamic";

const NO_STORE = { "Cache-Control": "no-store, max-age=0" };

type Params = { params: Promise<{ id: string }> };

export async function GET(_req: Request, { params }: Params) {
  try {
    const { id } = await params;
    const root = getMyTradingSpaceRoot();
    const job = readJob(root, id);
    if (!job) {
      return NextResponse.json({ ok: false, error: "Job not found" }, { status: 404, headers: NO_STORE });
    }
    return NextResponse.json({ ok: true, job }, { headers: NO_STORE });
  } catch (e) {
    return NextResponse.json(
      { ok: false, error: e instanceof Error ? e.message : "Job load failed" },
      { status: 500, headers: NO_STORE },
    );
  }
}
