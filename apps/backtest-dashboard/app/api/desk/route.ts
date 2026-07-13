import { NextResponse } from "next/server";
import fs from "fs";
import path from "path";
import { execFileSync } from "child_process";
import { getMyTradingSpaceRoot } from "@/app/lib/mtsRoot";
import { findMasterPilot } from "@/app/lib/masterPilot";

export const dynamic = "force-dynamic";

function deskDir(root: string) {
  return path.join(root, "data", "output", "desk");
}

function readJson<T>(filePath: string): T | null {
  if (!fs.existsSync(filePath)) return null;
  try {
    return JSON.parse(fs.readFileSync(filePath, "utf-8")) as T;
  } catch {
    return null;
  }
}

function refreshDesk(root: string, signalDate: string, allWatch: boolean) {
  const mts = path.join(root, "bin", "mts");
  const args = ["desk", "build", "--date", signalDate];
  if (allWatch) args.push("--all-watch");
  execFileSync(mts, args, { cwd: root, encoding: "utf-8", timeout: 120_000 });
}

const STALE_AFTER_MS = 12 * 60 * 60 * 1000; // 12 hours

function staleness(health: Record<string, unknown> | null): { stale: boolean; ageHours: number | null } {
  const generatedAt = health?.generated_at;
  if (typeof generatedAt !== "string") return { stale: true, ageHours: null };
  const ts = Date.parse(generatedAt);
  if (Number.isNaN(ts)) return { stale: true, ageHours: null };
  const ageMs = Date.now() - ts;
  return { stale: ageMs > STALE_AFTER_MS, ageHours: Math.round((ageMs / 3_600_000) * 10) / 10 };
}

export async function GET(req: Request) {
  try {
    const root = getMyTradingSpaceRoot();
    const url = new URL(req.url);
    const dateParam = url.searchParams.get("date");
    const refresh = url.searchParams.get("refresh") === "1";
    const allWatch = url.searchParams.get("all_watch") === "1";

    const master = findMasterPilot(root, dateParam);
    const signalDate = master?.signalDate ?? dateParam ?? new Date().toISOString().slice(0, 10);

    const healthPath = path.join(deskDir(root), "market_health.json");
    const candidatesPath = path.join(deskDir(root), `candidates_${signalDate}.json`);

    let refreshError: string | null = null;
    const existingHealth = readJson<Record<string, unknown>>(healthPath);
    const needsAutoRefresh = !refresh && staleness(existingHealth).stale;

    if (refresh || needsAutoRefresh || !fs.existsSync(healthPath) || !fs.existsSync(candidatesPath)) {
      try {
        refreshDesk(root, signalDate, allWatch);
      } catch (e) {
        refreshError = e instanceof Error ? e.message : "Desk build failed";
        if (!fs.existsSync(healthPath) && !fs.existsSync(candidatesPath)) {
          return NextResponse.json(
            {
              ok: false,
              error: refreshError,
              hint: `./bin/mts desk build --date ${signalDate}`,
            },
            { status: 500 },
          );
        }
      }
    }

    const health = readJson<Record<string, unknown>>(healthPath);
    const candidates = readJson<Record<string, unknown>>(candidatesPath);

    if (!health && !candidates) {
      return NextResponse.json(
        {
          ok: false,
          signal_date: signalDate,
          error: "No desk data. Run: ./bin/mts desk build",
        },
        { status: 404 },
      );
    }

    const { stale, ageHours } = staleness(health);

    return NextResponse.json(
      {
        ok: true,
        signal_date: signalDate,
        master_path: master ? path.relative(root, master.path).replace(/\\/g, "/") : null,
        health,
        candidates,
        freshness: {
          stale,
          age_hours: ageHours,
          refresh_attempted: refresh || needsAutoRefresh,
          refresh_error: refreshError,
        },
      },
      { headers: { "Cache-Control": "no-store" } },
    );
  } catch (e) {
    return NextResponse.json(
      { ok: false, error: e instanceof Error ? e.message : "Desk load failed" },
      { status: 500 },
    );
  }
}
