"""
trade_sim.py — Bar-by-bar trade simulation for labeled backtest signals.

The existing backtest labels a BUY as TP when ``High >= target_1`` anywhere in
the eval window. That is a *signal quality* label, not a P&L: it ignores the
stop, gaps, slippage, and time exits. This module converts a signal plus its
Phoenix trade levels into a simulated trade with a single deterministic exit
so expectancy can be measured in R-multiples and percent.

Rules (long only)
-----------------
- Entry: next session open after ``signal_date`` (``entry_mode="next_open"``)
  or the signal-date close (``entry_mode="signal_close"``). Slippage is applied
  against the trader on both sides.
- Stop: Phoenix ``stop_price``; when missing, ``default_stop_pct`` below entry.
- Target: Phoenix ``target_1``; when missing, ``default_target_pct`` above entry.
- Exit precedence on a single bar: if the bar opens through the stop it fills at
  the open (gap). If both stop and target are touched intra-bar the exit is the
  ``same_bar_priority`` side (default ``stop`` — conservative).
- Time exit: if neither level is hit by ``max_holding_days`` calendar days after
  entry, exit at the last available close in the window.

Only bars strictly after ``signal_date`` are used for fills, so there is no
lookahead into the signal itself.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import date, timedelta
from typing import Any, Dict, List, Optional, Sequence

import pandas as pd

EXIT_STOP = "stop"
EXIT_TARGET = "target"
EXIT_TIME = "time"
EXIT_NO_DATA = "no_data"


@dataclass(frozen=True)
class ExecutionAssumptions:
    slippage_bps: float = 10.0
    commission_pct: float = 0.0
    entry_mode: str = "next_open"
    same_bar_priority: str = EXIT_STOP
    max_holding_days: int = 15
    default_stop_pct: float = 7.0
    default_target_pct: float = 5.0

    def __post_init__(self) -> None:
        if self.entry_mode not in {"next_open", "signal_close"}:
            raise ValueError(f"entry_mode must be next_open|signal_close, got {self.entry_mode}")
        if self.same_bar_priority not in {EXIT_STOP, EXIT_TARGET}:
            raise ValueError(f"same_bar_priority must be stop|target, got {self.same_bar_priority}")
        if self.max_holding_days <= 0:
            raise ValueError("max_holding_days must be positive")

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class TradeOutcome:
    ticker: str
    signal_date: str
    entry_date: Optional[str]
    entry_price: Optional[float]
    stop_price: Optional[float]
    target_price: Optional[float]
    stop_source: str
    target_source: str
    exit_date: Optional[str]
    exit_price: Optional[float]
    exit_reason: str
    return_pct: Optional[float]
    r_multiple: Optional[float]
    risk_pct: Optional[float]
    holding_days: Optional[int]
    bars_held: int
    mae_pct: Optional[float]
    mfe_pct: Optional[float]
    error: Optional[str] = None
    meta: Dict[str, Any] = field(default_factory=dict)

    @property
    def is_win(self) -> bool:
        return self.return_pct is not None and self.return_pct > 0

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        d["is_win"] = self.is_win
        return d


def _r4(x: Optional[float]) -> Optional[float]:
    return None if x is None else round(float(x), 4)


def _no_data(
    ticker: str,
    signal_date: date,
    stop_price: Optional[float],
    target_price: Optional[float],
    stop_source: str,
    target_source: str,
    error: str,
    meta: Dict[str, Any],
) -> TradeOutcome:
    return TradeOutcome(
        ticker=ticker.upper(),
        signal_date=signal_date.isoformat(),
        entry_date=None,
        entry_price=None,
        stop_price=stop_price,
        target_price=target_price,
        stop_source=stop_source,
        target_source=target_source,
        exit_date=None,
        exit_price=None,
        exit_reason=EXIT_NO_DATA,
        return_pct=None,
        r_multiple=None,
        risk_pct=None,
        holding_days=None,
        bars_held=0,
        mae_pct=None,
        mfe_pct=None,
        error=error,
        meta=meta,
    )


def _normalize_bars(bars: Optional[pd.DataFrame]) -> pd.DataFrame:
    if bars is None or getattr(bars, "empty", True):
        return pd.DataFrame(columns=["Open", "High", "Low", "Close"])
    df = bars
    if isinstance(df.columns, pd.MultiIndex):
        df = df.copy()
        df.columns = df.columns.get_level_values(0)
    missing = [c for c in ("Open", "High", "Low", "Close") if c not in df.columns]
    if missing:
        raise ValueError(f"bars missing columns: {missing}")
    idx = pd.to_datetime(df.index)
    df = df.copy()
    df.index = idx
    return df.sort_index()


def _bar_date(ts: Any) -> date:
    return ts.date() if hasattr(ts, "date") else pd.Timestamp(ts).date()


def simulate_trade(
    *,
    ticker: str,
    signal_date: date,
    bars: Optional[pd.DataFrame],
    signal_close: Optional[float],
    stop_price: Optional[float],
    target_price: Optional[float],
    assumptions: Optional[ExecutionAssumptions] = None,
    meta: Optional[Dict[str, Any]] = None,
) -> TradeOutcome:
    """
    Simulate one long trade from a signal.

    ``bars`` must cover the signal date (for ``signal_close`` mode) through at
    least ``max_holding_days`` after it. Bars on or before ``signal_date`` are
    never used for exits.
    """
    a = assumptions or ExecutionAssumptions()
    meta = dict(meta or {})
    slip = a.slippage_bps / 10_000.0

    stop_source = "phoenix" if stop_price and stop_price > 0 else "default_pct"
    target_source = "phoenix" if target_price and target_price > 0 else "default_pct"

    try:
        df = _normalize_bars(bars)
    except ValueError as exc:
        return _no_data(ticker, signal_date, stop_price, target_price, stop_source, target_source, str(exc), meta)

    forward = df[[_bar_date(ts) > signal_date for ts in df.index]] if len(df) else df
    if forward.empty:
        return _no_data(
            ticker, signal_date, stop_price, target_price, stop_source, target_source,
            "no forward bars after signal_date", meta,
        )

    if a.entry_mode == "next_open":
        entry_ts = forward.index[0]
        raw_entry = float(forward.iloc[0]["Open"])
        exit_bars = forward
    else:
        if signal_close is None or signal_close <= 0:
            on_signal = df[[_bar_date(ts) <= signal_date for ts in df.index]]
            if on_signal.empty:
                return _no_data(
                    ticker, signal_date, stop_price, target_price, stop_source, target_source,
                    "signal_close unavailable", meta,
                )
            signal_close = float(on_signal.iloc[-1]["Close"])
        entry_ts = pd.Timestamp(signal_date)
        raw_entry = float(signal_close)
        exit_bars = forward

    entry_price = raw_entry * (1.0 + slip)
    entry_d = _bar_date(entry_ts)

    stop = float(stop_price) if stop_source == "phoenix" else entry_price * (1.0 - a.default_stop_pct / 100.0)
    target = (
        float(target_price) if target_source == "phoenix" else entry_price * (1.0 + a.default_target_pct / 100.0)
    )
    if stop >= entry_price:
        meta["stop_adjusted"] = f"stop {stop:.4f} >= entry {entry_price:.4f}; using default_stop_pct"
        stop = entry_price * (1.0 - a.default_stop_pct / 100.0)
        stop_source = "default_pct"
    if target <= entry_price:
        meta["target_adjusted"] = f"target {target:.4f} <= entry {entry_price:.4f}; using default_target_pct"
        target = entry_price * (1.0 + a.default_target_pct / 100.0)
        target_source = "default_pct"

    risk_per_share = entry_price - stop
    deadline = entry_d + timedelta(days=a.max_holding_days)

    window = exit_bars[[_bar_date(ts) <= deadline for ts in exit_bars.index]]
    if window.empty:
        window = exit_bars.iloc[:1]

    exit_price: Optional[float] = None
    exit_reason = EXIT_TIME
    exit_ts = window.index[-1]
    lowest = float("inf")
    highest = float("-inf")
    bars_held = 0

    for ts, row in window.iterrows():
        o, h, l, c = float(row["Open"]), float(row["High"]), float(row["Low"]), float(row["Close"])
        bars_held += 1
        lowest = min(lowest, l)
        highest = max(highest, h)

        entered_this_bar = a.entry_mode == "next_open" and bars_held == 1
        if not entered_this_bar:
            if o <= stop:
                exit_price, exit_reason, exit_ts = o, EXIT_STOP, ts
                break
            if o >= target:
                exit_price, exit_reason, exit_ts = o, EXIT_TARGET, ts
                break

        hit_stop = l <= stop
        hit_target = h >= target
        if hit_stop and hit_target:
            if a.same_bar_priority == EXIT_STOP:
                exit_price, exit_reason, exit_ts = stop, EXIT_STOP, ts
            else:
                exit_price, exit_reason, exit_ts = target, EXIT_TARGET, ts
            break
        if hit_stop:
            exit_price, exit_reason, exit_ts = stop, EXIT_STOP, ts
            break
        if hit_target:
            exit_price, exit_reason, exit_ts = target, EXIT_TARGET, ts
            break
        exit_price = c

    assert exit_price is not None
    fill_exit = exit_price * (1.0 - slip)
    gross_ret = (fill_exit - entry_price) / entry_price
    net_ret = gross_ret - 2.0 * (a.commission_pct / 100.0)
    exit_d = _bar_date(exit_ts)

    r_mult = (fill_exit - entry_price) / risk_per_share if risk_per_share > 0 else None
    mae = (lowest - entry_price) / entry_price * 100.0 if lowest != float("inf") else None
    mfe = (highest - entry_price) / entry_price * 100.0 if highest != float("-inf") else None

    return TradeOutcome(
        ticker=ticker.upper(),
        signal_date=signal_date.isoformat(),
        entry_date=entry_d.isoformat(),
        entry_price=_r4(entry_price),
        stop_price=_r4(stop),
        target_price=_r4(target),
        stop_source=stop_source,
        target_source=target_source,
        exit_date=exit_d.isoformat(),
        exit_price=_r4(fill_exit),
        exit_reason=exit_reason,
        return_pct=_r4(net_ret * 100.0),
        r_multiple=_r4(r_mult),
        risk_pct=_r4(risk_per_share / entry_price * 100.0),
        holding_days=(exit_d - entry_d).days,
        bars_held=bars_held,
        mae_pct=_r4(mae),
        mfe_pct=_r4(mfe),
        error=None,
        meta=meta,
    )


def outcomes_to_rows(outcomes: Sequence[TradeOutcome]) -> List[Dict[str, Any]]:
    return [o.to_dict() for o in outcomes]
