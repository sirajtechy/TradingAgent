"""Backtest evaluation helpers — confusion matrices, walk-forward splits, trade simulation."""

from .confusion import (
    AGENT_SIGNAL_SPECS,
    build_confusion_payload,
    confusion_from_rows,
    mcc,
)
from .expectancy import build_expectancy_report, format_report_text
from .trade_sim import ExecutionAssumptions, TradeOutcome, simulate_trade
from .walk_forward import split_walk_forward_windows

__all__ = [
    "AGENT_SIGNAL_SPECS",
    "ExecutionAssumptions",
    "TradeOutcome",
    "build_confusion_payload",
    "build_expectancy_report",
    "confusion_from_rows",
    "format_report_text",
    "mcc",
    "simulate_trade",
    "split_walk_forward_windows",
]
