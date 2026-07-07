"""Tom DeMark TD Sequential — exhaustion / timing setup (S-07)."""

from __future__ import annotations

from typing import Any, Dict, List

from agents.phoenix.models import OHLCVBar


def _td_count(bars: List[OHLCVBar], *, bearish: bool) -> int:
    """Count consecutive TD closes vs close 4 bars ago."""
    if len(bars) < 5:
        return 0
    count = 0
    for i in range(len(bars) - 1, 3, -1):
        ref = bars[i - 4].close
        cur = bars[i].close
        if ref <= 0:
            break
        if bearish:
            ok = cur < ref
        else:
            ok = cur > ref
        if ok:
            count += 1
        else:
            break
    return count


def detect_td_buy_setup(bars: List[OHLCVBar]) -> Dict[str, Any]:
    """
    Simplified TD buy timing: bearish TD9 completed (9 consecutive closes below
    close[4]) followed by first bullish flip (close > close[4]).
    """
    if len(bars) < 14:
        return {"confirmed": False, "reason": "insufficient_bars"}

    bear_count = 0
    for i in range(len(bars) - 10, len(bars)):
        window = bars[: i + 1]
        bear_count = _td_count(window, bearish=True)
        if bear_count >= 9:
            break

    if bear_count < 9:
        return {"confirmed": False, "reason": "no_td9_sell_setup", "bearish_count": bear_count}

    last = bars[-1]
    ref = bars[-5].close if len(bars) >= 5 else None
    bullish_flip = ref is not None and ref > 0 and last.close > ref
    return {
        "confirmed": bullish_flip,
        "bearish_count": bear_count,
        "bullish_flip": bullish_flip,
    }
