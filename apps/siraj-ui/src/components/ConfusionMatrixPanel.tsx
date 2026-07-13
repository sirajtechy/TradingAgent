import type { MatrixMetrics } from "../types";

const BUCKET = {
  TP: "text-emerald-400 border-emerald-500/40 bg-emerald-500/10",
  FP: "text-orange-300 border-orange-500/40 bg-orange-500/10",
  FN: "text-red-400 border-red-500/40 bg-red-500/10",
  TN: "text-cyan-300 border-cyan-500/40 bg-cyan-500/10",
};

type Props = {
  metrics?: MatrixMetrics | null;
  minScore: number;
  includeWatch: boolean;
  onMinScore: (v: number) => void;
  onIncludeWatch: (v: boolean) => void;
  fpCount?: number;
  fnCount?: number;
  precisionPct?: number | null;
  recallPct?: number | null;
};

export default function ConfusionMatrixPanel({
  metrics,
  minScore,
  includeWatch,
  onMinScore,
  onIncludeWatch,
  fpCount,
  fnCount,
  precisionPct,
  recallPct,
}: Props) {
  const m = metrics;
  return (
    <div className="precision-hero">
      <div className="grid sm:grid-cols-4 gap-4 mb-4">
        <div className="rounded-lg border border-emerald-500/30 bg-emerald-500/5 p-3">
          <div className="text-xs text-[var(--text-dim)]">Precision (TP accuracy)</div>
          <div className="text-3xl font-bold text-emerald-400">{precisionPct != null ? `${precisionPct}%` : "—"}</div>
          <div className="text-[10px] text-[var(--text-dim)]">Maximize · cut FP</div>
        </div>
        <div className="rounded-lg border border-amber-500/30 bg-amber-500/5 p-3">
          <div className="text-xs text-[var(--text-dim)]">Recall (catch winners)</div>
          <div className="text-3xl font-bold text-amber-300">{recallPct != null ? `${recallPct}%` : "—"}</div>
          <div className="text-[10px] text-[var(--text-dim)]">FN = missed ops</div>
        </div>
        <div className={`rounded-lg border p-3 ${BUCKET.FP}`}>
          <div className="text-xs opacity-80">False positives</div>
          <div className="text-3xl font-bold">{fpCount ?? m?.FP ?? 0}</div>
        </div>
        <div className={`rounded-lg border p-3 ${BUCKET.FN}`}>
          <div className="text-xs opacity-80">False negatives</div>
          <div className="text-3xl font-bold">{fnCount ?? m?.FN ?? 0}</div>
        </div>
      </div>

      <div className="overflow-x-auto rounded-xl border border-[var(--border)] mb-4">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-[var(--border)] text-xs uppercase text-[var(--text-dim)]">
              <th className="p-3 text-left"></th>
              <th className="p-3">Target hit</th>
              <th className="p-3">Target missed</th>
            </tr>
          </thead>
          <tbody>
            <tr className="border-b border-[var(--border)]/50">
              <td className="p-3 font-medium">
                Predicted BUY{includeWatch ? "+WATCH" : ""} ≥{minScore}
              </td>
              <td className="cm-cell-tp p-3 text-center">TP: {m?.TP ?? 0}</td>
              <td className="cm-cell-fp p-3 text-center">FP: {m?.FP ?? 0}</td>
            </tr>
            <tr>
              <td className="p-3 font-medium">Not predicted</td>
              <td className="cm-cell-fn p-3 text-center">FN: {m?.FN ?? 0}</td>
              <td className="cm-cell-tn p-3 text-center">TN: {m?.TN ?? 0}</td>
            </tr>
          </tbody>
        </table>
      </div>

      <div className="flex flex-wrap gap-4 items-center text-sm">
        <label className="flex items-center gap-2">
          Min score: <strong>{minScore}</strong>
          <input type="range" min={60} max={90} value={minScore} onChange={(e) => onMinScore(Number(e.target.value))} className="w-40" />
        </label>
        <label className="flex items-center gap-2 text-[var(--text-dim)]">
          <input type="checkbox" checked={includeWatch} onChange={(e) => onIncludeWatch(e.target.checked)} />
          Include WATCH
        </label>
        <button type="button" onClick={() => onMinScore(80)} className="px-3 py-1 rounded-lg border border-emerald-500/40 text-emerald-300 text-xs hover:bg-emerald-500/10">
          Precision preset (80)
        </button>
        <button
          type="button"
          onClick={() => { onMinScore(70); onIncludeWatch(true); }}
          className="px-3 py-1 rounded-lg border border-amber-500/40 text-amber-300 text-xs hover:bg-amber-500/10"
        >
          Recall preset (70 + WATCH)
        </button>
      </div>
    </div>
  );
}
