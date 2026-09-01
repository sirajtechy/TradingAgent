"""
expectancy.py — Aggregate simulated trade outcomes into money metrics.

Consumes ``TradeOutcome`` rows (see ``trade_sim.py``) and produces the numbers
that actually decide whether a signal is tradeable: win rate, average win /
loss, expectancy (percent and R), profit factor, payoff ratio, streaks, a
sequential equal-weight equity curve with max drawdown, and slice breakdowns
(sector, Phoenix score bucket, chase risk, exit reason, signal date).
"""

from __future__ import annotations

from collections import OrderedDict
from typing import Any, Dict, Iterable, List, Optional, Sequence

MIN_TRADES_FOR_VERDICT = 30
EDGE_EXPECTANCY_R = 0.15
EDGE_PROFIT_FACTOR = 1.25

SCORE_BUCKETS: Sequence[tuple] = (
    ("<60", 0.0, 60.0),
    ("60-70", 60.0, 70.0),
    ("70-80", 70.0, 80.0),
    ("80-90", 80.0, 90.0),
    ("90+", 90.0, float("inf")),
)


def _r(x: Optional[float], nd: int = 4) -> Optional[float]:
    return None if x is None else round(float(x), nd)


def _mean(xs: Sequence[float]) -> Optional[float]:
    return (sum(xs) / len(xs)) if xs else None


def _median(xs: Sequence[float]) -> Optional[float]:
    if not xs:
        return None
    s = sorted(xs)
    n = len(s)
    mid = n // 2
    return s[mid] if n % 2 else (s[mid - 1] + s[mid]) / 2.0


def _max_streak(flags: Sequence[bool], want: bool) -> int:
    best = cur = 0
    for f in flags:
        if f is want:
            cur += 1
            best = max(best, cur)
        else:
            cur = 0
    return best


def score_bucket(score: Optional[float]) -> str:
    if score is None:
        return "n/a"
    for label, lo, hi in SCORE_BUCKETS:
        if lo <= float(score) < hi:
            return label
    return "n/a"


def _filled(rows: Iterable[Dict[str, Any]]) -> List[Dict[str, Any]]:
    return [r for r in rows if r.get("return_pct") is not None and r.get("exit_reason") != "no_data"]


def _sorted_by_entry(rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    return sorted(rows, key=lambda r: (r.get("entry_date") or "", r.get("exit_date") or "", r.get("ticker") or ""))


def core_stats(rows: Iterable[Dict[str, Any]]) -> Dict[str, Any]:
    """Win/loss/expectancy stats for a set of filled outcomes."""
    filled = _filled(rows)
    n = len(filled)
    if n == 0:
        return {
            "trades": 0,
            "wins": 0,
            "losses": 0,
            "win_rate_pct": None,
            "avg_return_pct": None,
            "median_return_pct": None,
            "avg_win_pct": None,
            "avg_loss_pct": None,
            "payoff_ratio": None,
            "expectancy_pct": None,
            "expectancy_r": None,
            "avg_r": None,
            "profit_factor": None,
            "gross_profit_pct": 0.0,
            "gross_loss_pct": 0.0,
            "avg_holding_days": None,
            "avg_mae_pct": None,
            "avg_mfe_pct": None,
            "max_consecutive_losses": 0,
            "max_consecutive_wins": 0,
        }

    rets = [float(r["return_pct"]) for r in filled]
    wins = [x for x in rets if x > 0]
    losses = [x for x in rets if x <= 0]
    r_mults = [float(r["r_multiple"]) for r in filled if r.get("r_multiple") is not None]
    holds = [int(r["holding_days"]) for r in filled if r.get("holding_days") is not None]
    maes = [float(r["mae_pct"]) for r in filled if r.get("mae_pct") is not None]
    mfes = [float(r["mfe_pct"]) for r in filled if r.get("mfe_pct") is not None]

    win_rate = len(wins) / n
    avg_win = _mean(wins)
    avg_loss = _mean(losses)
    gross_profit = sum(wins)
    gross_loss = -sum(losses)
    profit_factor = (gross_profit / gross_loss) if gross_loss > 0 else (None if gross_profit == 0 else float("inf"))
    payoff = (avg_win / abs(avg_loss)) if (avg_win is not None and avg_loss not in (None, 0.0)) else None
    expectancy_pct = _mean(rets)
    expectancy_r = _mean(r_mults)

    flags = [x > 0 for x in rets]
    return {
        "trades": n,
        "wins": len(wins),
        "losses": len(losses),
        "win_rate_pct": _r(win_rate * 100.0, 2),
        "avg_return_pct": _r(expectancy_pct),
        "median_return_pct": _r(_median(rets)),
        "avg_win_pct": _r(avg_win),
        "avg_loss_pct": _r(avg_loss),
        "payoff_ratio": _r(payoff),
        "expectancy_pct": _r(expectancy_pct),
        "expectancy_r": _r(expectancy_r),
        "avg_r": _r(expectancy_r),
        "profit_factor": (None if profit_factor is None else (999.0 if profit_factor == float("inf") else _r(profit_factor))),
        "gross_profit_pct": _r(gross_profit),
        "gross_loss_pct": _r(gross_loss),
        "avg_holding_days": _r(_mean(holds), 2),
        "avg_mae_pct": _r(_mean(maes)),
        "avg_mfe_pct": _r(_mean(mfes)),
        "max_consecutive_losses": _max_streak(flags, False),
        "max_consecutive_wins": _max_streak(flags, True),
    }


def equity_curve(rows: Iterable[Dict[str, Any]], *, risk_per_trade_pct: float = 1.0) -> Dict[str, Any]:
    """
    Sequential equity curve assuming every trade risks ``risk_per_trade_pct`` of
    equity (fixed-fractional, position sized off the stop). Uses R-multiples,
    falling back to percent return when R is unavailable.
    """
    filled = _sorted_by_entry(_filled(rows))
    equity = 100.0
    peak = equity
    max_dd = 0.0
    points: List[Dict[str, Any]] = []
    frac = risk_per_trade_pct / 100.0
    for r in filled:
        rm = r.get("r_multiple")
        if rm is not None:
            equity *= 1.0 + frac * float(rm)
        else:
            equity *= 1.0 + float(r["return_pct"]) / 100.0 * frac
        peak = max(peak, equity)
        dd = (peak - equity) / peak * 100.0 if peak > 0 else 0.0
        max_dd = max(max_dd, dd)
        points.append(
            {
                "entry_date": r.get("entry_date"),
                "exit_date": r.get("exit_date"),
                "ticker": r.get("ticker"),
                "r_multiple": r.get("r_multiple"),
                "equity": round(equity, 4),
                "drawdown_pct": round(dd, 4),
            }
        )
    return {
        "risk_per_trade_pct": risk_per_trade_pct,
        "start_equity": 100.0,
        "end_equity": round(equity, 4),
        "total_return_pct": round(equity - 100.0, 4),
        "max_drawdown_pct": round(max_dd, 4),
        "points": points,
    }


def _breakdown(rows: List[Dict[str, Any]], key_fn) -> "OrderedDict[str, Dict[str, Any]]":
    groups: Dict[str, List[Dict[str, Any]]] = {}
    for r in rows:
        groups.setdefault(str(key_fn(r)), []).append(r)
    out: "OrderedDict[str, Dict[str, Any]]" = OrderedDict()
    for k in sorted(groups):
        out[k] = core_stats(groups[k])
    return out


def _meta(r: Dict[str, Any], key: str) -> Any:
    return (r.get("meta") or {}).get(key)


def verdict(stats: Dict[str, Any]) -> Dict[str, Any]:
    n = stats.get("trades") or 0
    exp_r = stats.get("expectancy_r")
    pf = stats.get("profit_factor")
    reasons: List[str] = []
    if n < MIN_TRADES_FOR_VERDICT:
        reasons.append(f"only {n} filled trades (< {MIN_TRADES_FOR_VERDICT}) — not statistically meaningful")
    if exp_r is None:
        reasons.append("expectancy_r unavailable")
    elif exp_r < EDGE_EXPECTANCY_R:
        reasons.append(f"expectancy {exp_r:.2f}R below {EDGE_EXPECTANCY_R}R threshold")
    if pf is None:
        reasons.append("profit_factor unavailable")
    elif pf < EDGE_PROFIT_FACTOR:
        reasons.append(f"profit factor {pf:.2f} below {EDGE_PROFIT_FACTOR}")

    if not reasons:
        label = "edge_candidate"
    elif n < MIN_TRADES_FOR_VERDICT:
        label = "insufficient_sample"
    else:
        label = "no_edge_at_these_assumptions"
    return {
        "label": label,
        "reasons": reasons,
        "thresholds": {
            "min_trades": MIN_TRADES_FOR_VERDICT,
            "min_expectancy_r": EDGE_EXPECTANCY_R,
            "min_profit_factor": EDGE_PROFIT_FACTOR,
        },
        "note": "Advisory only. A human makes the trade decision (AGENTS.md).",
    }


def build_expectancy_report(
    rows: Iterable[Dict[str, Any]],
    *,
    assumptions: Optional[Dict[str, Any]] = None,
    risk_per_trade_pct: float = 1.0,
    meta: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    row_list = list(rows)
    filled = _filled(row_list)
    filled_ids = {id(r) for r in filled}
    unfilled = [r for r in row_list if id(r) not in filled_ids]
    unfilled_counts: Dict[str, int] = {}
    for r in unfilled:
        k = str(r.get("error") or r.get("exit_reason") or "unknown")
        unfilled_counts[k] = unfilled_counts.get(k, 0) + 1
    overall = core_stats(filled)
    return {
        "schema_version": "1.0.0",
        "meta": meta or {},
        "assumptions": assumptions or {},
        "signals_total": len(row_list),
        "trades_filled": len(filled),
        "trades_unfilled": len(unfilled),
        "unfilled_reasons": dict(sorted(unfilled_counts.items())),
        "overall": overall,
        "verdict": verdict(overall),
        "equity": equity_curve(filled, risk_per_trade_pct=risk_per_trade_pct),
        "by_exit_reason": _breakdown(filled, lambda r: r.get("exit_reason")),
        "by_sector": _breakdown(filled, lambda r: _meta(r, "sector") or "n/a"),
        "by_phoenix_score": _breakdown(filled, lambda r: score_bucket(_meta(r, "phoenix_score"))),
        "by_chase_risk": _breakdown(filled, lambda r: _meta(r, "chase_risk") or "n/a"),
        "by_signal_date": _breakdown(filled, lambda r: r.get("signal_date")),
        "by_stop_source": _breakdown(filled, lambda r: r.get("stop_source")),
        "trades": _sorted_by_entry(row_list),
    }


def format_report_text(report: Dict[str, Any]) -> str:
    o = report["overall"]
    a = report.get("assumptions") or {}
    v = report.get("verdict") or {}
    eq = report.get("equity") or {}

    def f(x: Any, suffix: str = "") -> str:
        return "n/a" if x is None else f"{x}{suffix}"

    lines = [
        "=== Trade simulation — expectancy report ===",
        f"signals: {report['signals_total']}  filled: {report['trades_filled']}  unfilled: {report['trades_unfilled']}",
        (
            f"entry={a.get('entry_mode')}  slippage={a.get('slippage_bps')}bps  "
            f"hold<={a.get('max_holding_days')}d  same-bar={a.get('same_bar_priority')}  "
            f"default stop={a.get('default_stop_pct')}%  default target={a.get('default_target_pct')}%"
        ),
        "",
        f"win rate      : {f(o['win_rate_pct'], '%')}   ({o['wins']}W / {o['losses']}L)",
        f"avg win/loss  : {f(o['avg_win_pct'], '%')} / {f(o['avg_loss_pct'], '%')}   payoff {f(o['payoff_ratio'])}",
        f"expectancy    : {f(o['expectancy_pct'], '%')} per trade   {f(o['expectancy_r'], 'R')}",
        f"profit factor : {f(o['profit_factor'])}",
        f"avg hold      : {f(o['avg_holding_days'], 'd')}   MAE {f(o['avg_mae_pct'], '%')}   MFE {f(o['avg_mfe_pct'], '%')}",
        f"streaks       : {o['max_consecutive_wins']}W max / {o['max_consecutive_losses']}L max",
        (
            f"equity (risk {eq.get('risk_per_trade_pct')}%/trade): "
            f"{f(eq.get('total_return_pct'), '%')} total, max DD {f(eq.get('max_drawdown_pct'), '%')}"
        ),
        "",
        f"verdict       : {v.get('label')}",
    ]
    for r in v.get("reasons") or []:
        lines.append(f"  - {r}")

    def section(title: str, table: Dict[str, Dict[str, Any]]) -> None:
        if not table:
            return
        lines.append("")
        lines.append(f"-- {title} --")
        lines.append(f"{'bucket':<28}{'n':>5}{'win%':>8}{'exp%':>9}{'expR':>8}{'PF':>8}")
        for k, s in table.items():
            lines.append(
                f"{k[:27]:<28}{s['trades']:>5}"
                f"{f(s['win_rate_pct']):>8}{f(s['expectancy_pct']):>9}{f(s['expectancy_r']):>8}{f(s['profit_factor']):>8}"
            )

    section("by exit reason", report.get("by_exit_reason") or {})
    section("by phoenix score", report.get("by_phoenix_score") or {})
    section("by chase risk", report.get("by_chase_risk") or {})
    section("by sector", report.get("by_sector") or {})
    if report.get("unfilled_reasons"):
        lines.append("")
        lines.append("-- unfilled --")
        for k, cnt in report["unfilled_reasons"].items():
            lines.append(f"  {cnt:>4}  {k}")
    return "\n".join(lines)
