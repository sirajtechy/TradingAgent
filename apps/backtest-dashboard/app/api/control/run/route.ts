import { NextResponse } from "next/server";
import { getWorkflow } from "@/app/lib/controlCatalog";
import { startJob } from "@/app/lib/controlRunner";

export const dynamic = "force-dynamic";

const NO_STORE = { "Cache-Control": "no-store, max-age=0" };

export async function POST(req: Request) {
  try {
    const body = (await req.json()) as { workflowId?: string; params?: Record<string, unknown> };
    const workflowId = body.workflowId;
    if (!workflowId) {
      return NextResponse.json({ ok: false, error: "workflowId required" }, { status: 400 });
    }
    const workflow = getWorkflow(workflowId);
    if (!workflow) {
      return NextResponse.json({ ok: false, error: `Unknown workflow: ${workflowId}` }, { status: 400 });
    }

    const params = body.params ?? {};

    for (const field of workflow.fields) {
      if (!field.required) continue;
      const val = params[field.id];
      if (val === undefined || val === null || val === "") {
        return NextResponse.json(
          { ok: false, error: `${field.label} is required` },
          { status: 400 },
        );
      }
    }

    const job = startJob(workflow, params);
    return NextResponse.json({ ok: true, job }, { headers: NO_STORE });
  } catch (e) {
    return NextResponse.json(
      { ok: false, error: e instanceof Error ? e.message : "Failed to start job" },
      { status: 500, headers: NO_STORE },
    );
  }
}
