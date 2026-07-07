import { NextResponse } from "next/server";
import { WORKFLOW_CATEGORIES, WORKFLOWS } from "@/app/lib/controlCatalog";
import { loadHalalSectors } from "@/app/lib/controlRunner";
import { getMyTradingSpaceRoot } from "@/app/lib/mtsRoot";

export const dynamic = "force-dynamic";

const NO_STORE = { "Cache-Control": "no-store, max-age=0" };

export async function GET() {
  try {
    const root = getMyTradingSpaceRoot();
    const sectors = loadHalalSectors(root);
    const workflows = WORKFLOWS.map((w) => {
      if (w.id !== "sector") return w;
      return {
        ...w,
        fields: w.fields.map((f) =>
          f.id === "sector" ? { ...f, options: sectors.length ? sectors : f.options } : f,
        ),
      };
    });
    return NextResponse.json(
      { ok: true, categories: WORKFLOW_CATEGORIES, workflows },
      { headers: NO_STORE },
    );
  } catch (e) {
    return NextResponse.json(
      { ok: false, error: e instanceof Error ? e.message : "Catalog load failed" },
      { status: 500, headers: NO_STORE },
    );
  }
}
