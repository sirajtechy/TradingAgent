// The legacy root page (`app/page.tsx`) statically imports two gitignored JSON exports from
// the retired prediction dashboard. On a fresh clone / CI / Render they do not exist and
// `next build` fails at module resolution. Write empty, type-shaped placeholders so the build
// (and the Research Lab routes, which never read these) can proceed. Real files are left untouched.
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const dataDir = path.join(path.dirname(fileURLToPath(import.meta.url)), "..", "app", "data");

const placeholders = {
  "dashboard-data.json": {
    meta: { window: "", months: 0, sectors: [], generated: "" },
    summaries: [],
    signals: [],
  },
  "prediction-data.json": {
    meta: { date: "", agents: "", totalTickers: 0, errors: 0 },
    summary: { bullish: 0, bearish: 0, neutral: 0, avgScore: 0, agreementRate: 0, conflictCount: 0 },
    sectorSummaries: {},
    predictions: [],
    highConfidenceSetups: [],
  },
};

fs.mkdirSync(dataDir, { recursive: true });
for (const [name, body] of Object.entries(placeholders)) {
  const target = path.join(dataDir, name);
  if (fs.existsSync(target)) continue;
  fs.writeFileSync(target, JSON.stringify(body, null, 2) + "\n");
  console.log(`[ensure-legacy-data] wrote placeholder ${path.relative(process.cwd(), target)}`);
}
