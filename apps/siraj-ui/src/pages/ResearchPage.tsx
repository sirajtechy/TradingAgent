import { useState } from "react";
import { Crown, Microscope } from "lucide-react";
import { BtnPrimary, Card, PageHeader, SectionLabel } from "../components/ui";
import { api, todayIso } from "../services/api";

export default function ResearchPage() {
  const [ticker, setTicker] = useState("AAPL");
  const [date, setDate] = useState(todayIso());
  const [data, setData] = useState<Record<string, unknown> | null>(null);
  const [chief, setChief] = useState<Record<string, unknown> | null>(null);
  const [err, setErr] = useState<string | null>(null);

  return (
    <>
      <PageHeader title="Research" description="8-agent fusion deep dive and Chief of Staff brief." />

      <div className="space-y-6">
        <section>
          <SectionLabel>
            <Microscope className="w-4 h-4" /> Ticker analyze
          </SectionLabel>
          <Card>
            <div className="flex flex-wrap gap-2 mb-4">
              <input
                value={ticker}
                onChange={(e) => setTicker(e.target.value.toUpperCase())}
                className="bg-[var(--bg)] border border-[var(--border)] rounded-lg px-3 py-2 text-sm w-24"
              />
              <input type="date" value={date} onChange={(e) => setDate(e.target.value)} className="bg-[var(--bg)] border border-[var(--border)] rounded-lg px-2 py-2 text-sm" />
              <BtnPrimary
                onClick={() => {
                  setErr(null);
                  api.analyze(ticker, date).then(setData).catch((e) => setErr(e.message));
                }}
              >
                Load cached analyze
              </BtnPrimary>
            </div>
            {err && <p className="text-red-300 text-sm mb-2">{err}</p>}
            {data?.ok ? (
              <pre className="max-h-96 overflow-auto text-[11px] font-mono bg-black/30 rounded-lg p-3 border border-[var(--border)]">
                {JSON.stringify(data.data, null, 2)}
              </pre>
            ) : null}
          </Card>
        </section>

        <section>
          <SectionLabel>
            <Crown className="w-4 h-4" /> Chief of Staff
          </SectionLabel>
          <Card>
            <BtnPrimary onClick={() => api.chief(date).then(setChief).catch((e) => setErr(e.message))}>
              Load chief summary
            </BtnPrimary>
            {chief?.chief ? (
              <pre className="max-h-80 overflow-auto text-[11px] font-mono bg-black/30 rounded-lg p-3 border border-[var(--border)] mt-4">
                {JSON.stringify(chief.chief, null, 2)}
              </pre>
            ) : null}
          </Card>
        </section>
      </div>
    </>
  );
}
