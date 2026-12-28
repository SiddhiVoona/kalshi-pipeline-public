"""DUMMY STRATEGY. It picks a side from the letters in the ticker, like a coin flip.

It has no edge and is not based on anything I trade. It exists so the backtest, risk
checks and order handling have something to run.
"""

from __future__ import annotations

import hashlib
from typing import Protocol


class Strategy(Protocol):
    def decide(self, market: dict, candles: list[dict]) -> str | None:
        """'yes', 'no' or None. Sees only the past: no result, no later candles."""


class CoinFlip:
    def decide(self, market: dict, candles: list[dict]) -> str | None:
        if not candles:
            return None
        return ("yes", "no")[hashlib.sha256(market["ticker"].encode()).digest()[0] % 2]
