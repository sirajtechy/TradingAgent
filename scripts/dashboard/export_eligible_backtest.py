#!/usr/bin/env python3
"""Export eligible tickers + per-agent summary from master_pilot.json."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT = Path(__file__).resolve().parent.parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

AGENTS = (
    "technical",
    "phoenix",
    "elder",
    "stine",
    "minervini",
    "moglen",
    "breitstein",
    "mcintosh",
)

AGENT_SIGNAL_KEYS = {
    "technical": "technical_signal",
    "phoenix": "phoenix_signal_directional",
    "elder": "elder_signal",
    "stine": "stine_signal",
    "minervini": "minervini_signal",
    "moglen": "moglen_signal",
    "breitstein": "breitstein_signal",
    "mcintosh": "mcintosh_signal",
}


def _flat_row(sym: str, row: Dict[str, Any]) -> Dict[str, Any]:
    tf = row.get("technical_fusion") or {}
    ext = row.get("extension_guardrail") or {}
    metrics = ext.get("metrics") or {}
    paths = (row.get("phoenix_entry_paths") or []) if isinstance(row.get("phoenix_entry_paths"), list) else []

    out: Dict[str, Any] = {
        "ticker": sym.upper(),
        "sector": row.get("sector"),
        "eligible": False,
        "eligibility_reasons": [],
        "pass_enrichment": row.get("pass_enrichment"),
        "hard_filter_passed": row.get("hard_filter_passed"),
        "phoenix_signal": row.get("phoenix_signal"),
        "phoenix_score": row.get("phoenix_score"),
        "phoenix_entry_mode": row.get("phoenix_entry_mode"),
        "phoenix_entry_paths": ",".join(paths) if paths else None,
        "technical_signal": row.get("technical_signal"),
        "technical_score": row.get("technical_score"),
        "resilience_score": row.get("resilience_score"),
        "pattern_name": row.get("pattern_name"),
        "chase_risk": row.get("chase_risk") or ext.get("chase_risk"),
        "extension_justification": row.get("extension_justification") or ext.get("justification"),
        "entry_price": row.get("entry_price"),
        "stop_price": row.get("stop_price"),
        "target_t1": row.get("target_t1"),
        "target_t2": row.get("target_t2"),
        "backtest_target_price": row.get("backtest_target_price"),
        "target_hit": row.get("target_hit"),
        "target_hit_date": row.get("target_hit_date"),
        "extension_daily_5d_pct": row.get("extension_daily_5d_pct") or metrics.get("daily_change_5d_pct"),
        "extension_weekly_4w_pct": row.get("extension_weekly_4w_pct") or metrics.get("weekly_change_4w_pct"),
        "blend_signal": tf.get("blend_signal"),
        "consensus_entry_triggers": tf.get("consensus_entry_triggers"),
        "pass_reason": tf.get("pass_reason"),
    }

    for agent, key in AGENT_SIGNAL_KEYS.items():
        sig = row.get(key)
        if agent == "phoenix" and sig is None:
            sig = row.get("phoenix_signal")
            if str(sig or "").upper() in ("BUY", "WATCH", "AVOID"):
                sig = "bullish" if str(sig).upper() == "BUY" else ("neutral" if str(sig).upper() == "WATCH" else "bearish")
        out[f"{agent}_signal"] = sig
        ck = f"signal_correct_{agent}"
        if row.get(ck) is not None:
            out[ck] = row.get(ck)

    reasons: List[str] = []
    if row.get("pass_enrichment") is True:
        reasons.append("pass_enrichment")
    if str(row.get("technical_signal") or "").lower() == "bullish":
        reasons.append("technical_bullish")
    px = str(row.get("phoenix_signal") or "").upper()
    if px in ("BUY", "WATCH"):
        reasons.append(f"phoenix_{px.lower()}")
    for agent in AGENTS:
        if agent in ("technical", "phoenix"):
            continue
        if str(out.get(f"{agent}_signal") or "").lower() == "bullish":
            reasons.append(f"{agent}_bullish")

    out["eligibility_reasons"] = reasons
    out["eligible"] = len(reasons) > 0
    return out


def _agent_summary(rows: List[Dict[str, Any]], cm: Dict[str, Any]) -> Dict[str, Any]:
    by_agent_cm = ((cm.get("cumulative") or {}).get("by_agent") or {})
    summary: Dict[str, Any] = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "total_tickers": len(rows),
        "eligible_count": sum(1 for r in rows if r.get("eligible")),
        "pass_enrichment_count": sum(1 for r in rows if r.get("pass_enrichment") is True),
        "technical_bullish_count": sum(
            1 for r in rows if str(r.get("technical_signal") or "").lower() == "bullish"
        ),
        "phoenix_buy_count": sum(1 for r in rows if str(r.get("phoenix_signal") or "").upper() == "BUY"),
        "phoenix_watch_count": sum(1 for r in rows if str(r.get("phoenix_signal") or "").upper() == "WATCH"),
        "agents": {},
    }
    for agent in AGENTS:
        key = AGENT_SIGNAL_KEYS.get(agent, f"{agent}_signal")
        bullish = sum(1 for r in rows if str(r.get(key) or "").lower() == "bullish")
        summary["agents"][agent] = {
            "bullish_count": bullish,
            "confusion": by_agent_cm.get(agent),
        }
    summary["confusion_overall"] = (cm.get("cumulative") or {}).get("overall")
    summary["confusion_diagnostics"] = cm.get("diagnostics")
    return summary


def export_eligible(
    master_path: Path,
    *,
    output_json: Optional[Path] = None,
    output_xlsx: Optional[Path] = None,
) -> Dict[str, Any]:
    doc = json.loads(master_path.read_text(encoding="utf-8"))
    manifest = doc.get("manifest") or {}
    tickers = doc.get("tickers") or {}
    cm = doc.get("confusion_matrix") or {}

    all_rows: List[Dict[str, Any]] = []
    for sym, row in tickers.items():
        if not isinstance(row, dict) or row.get("error"):
            continue
        all_rows.append(_flat_row(str(sym), row))

    eligible = [r for r in all_rows if r.get("eligible")]
    pass_only = [r for r in all_rows if r.get("pass_enrichment") is True]
    summary = _agent_summary(all_rows, cm)
    summary["signal_date"] = manifest.get("signal_date")
    summary["backtest_signal_profile"] = manifest.get("backtest_signal_profile")
    summary["eval_days"] = manifest.get("eval_days")

    out_dir = master_path.parent
    json_path = output_json or out_dir / "eligible_stocks_export.json"
    xlsx_path = output_xlsx or out_dir / "eligible_stocks_export.xlsx"

    payload = {
        "schema_version": "1.0.0",
        "source": str(master_path.relative_to(ROOT)) if master_path.is_relative_to(ROOT) else str(master_path),
        "summary": summary,
        "eligible_tickers": eligible,
        "all_tickers": all_rows,
    }
    json_path.write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")

    try:
        import pandas as pd

        with pd.ExcelWriter(xlsx_path, engine="openpyxl") as xw:
            pd.DataFrame([summary]).to_excel(xw, sheet_name="Summary", index=False)
            agent_rows = []
            for agent, meta in summary.get("agents", {}).items():
                c = meta.get("confusion") or {}
                agent_rows.append(
                    {
                        "agent": agent,
                        "bullish_in_universe": meta.get("bullish_count"),
                        "TP": c.get("TP"),
                        "FP": c.get("FP"),
                        "FN": c.get("FN"),
                        "TN": c.get("TN"),
                        "precision_pct": c.get("precision_pct"),
                        "recall_pct": c.get("recall_pct"),
                        "abstention_rate_pct": c.get("abstention_rate_pct"),
                    }
                )
            pd.DataFrame(agent_rows).to_excel(xw, sheet_name="Agent_Matrix", index=False)
            pd.DataFrame(eligible).to_excel(xw, sheet_name="Eligible_All", index=False)
            pd.DataFrame(pass_only).to_excel(xw, sheet_name="PASS_Enrichment", index=False)
            for agent in AGENTS:
                key = f"{agent}_signal"
                bull = [r for r in all_rows if str(r.get(key) or "").lower() == "bullish"]
                if bull:
                    pd.DataFrame(bull).to_excel(xw, sheet_name=f"{agent}_bullish"[:31], index=False)
    except ImportError:
        xlsx_path = None

    from pipelines.technical_pass import write_technical_pass_from_master

    pass_path = write_technical_pass_from_master(master_path)

    return {
        "json": str(json_path),
        "xlsx": str(xlsx_path) if xlsx_path else None,
        "technical_pass": str(pass_path),
        "eligible_count": len(eligible),
        "summary": summary,
    }


def main() -> None:
    p = argparse.ArgumentParser(description="Export eligible stocks from master_pilot.json")
    p.add_argument("master_pilot", type=Path, help="Path to master_pilot.json")
    p.add_argument("--json-out", type=Path, default=None)
    p.add_argument("--xlsx-out", type=Path, default=None)
    args = p.parse_args()
    result = export_eligible(args.master_pilot, output_json=args.json_out, output_xlsx=args.xlsx_out)
    print(json.dumps(result, indent=2, default=str))


if __name__ == "__main__":
    main()
