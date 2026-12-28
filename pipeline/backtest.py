"""Backtest a strategy after fees, with the newest markets sealed away.

Three rules keep the result honest:
  * the strategy sees only candles that had ended when it decided, and never the result;
  * it pays the ask plus the fee, not the midpoint;
  * the newest 20% of markets is the holdout, scored only when you ask with final=True.
"""

from __future__ import annotations

from decimal import Decimal
from math import ceil, sqrt
from statistics import mean, stdev

from .fees import taker_fee
from .storage import Store
from .strategy import Strategy

HOLDOUT_FRAC = 0.2


def price_to_buy(side: str, candle: dict) -> Decimal:
    """Buying NO means selling YES at the bid, so it costs 1 minus the YES bid."""
    price = candle["yes_ask"] if side == "yes" else 1 - candle["yes_bid"]
    return Decimal(str(round(price, 4)))


def trade_all(store: Store, strategy: Strategy, markets: list[dict]) -> list[float]:
    """Profit in dollars from one contract per market."""
    profits = []
    for m in markets:
        now = (m["open_ts"] + m["close_ts"]) // 2  # halfway: an arbitrary choice for the demo
        candles = store.candles(m["ticker"], until=now)
        side = strategy.decide({k: v for k, v in m.items() if k != "result"}, candles)
        if side is None:
            continue
        price = price_to_buy(side, candles[-1])
        if not 0 < price < 1:
            continue
        payout = 1 if m["result"] == side else 0
        profits.append(float(payout - price - taker_fee(price, Decimal(1))))
    return profits


def summarize(profits: list[float]) -> dict:
    n = len(profits)
    if n < 2:
        return {"trades": n}
    avg, margin = mean(profits), 1.96 * stdev(profits) / sqrt(n)
    return {"trades": n, "win_rate": sum(p > 0 for p in profits) / n, "avg_profit": avg,
            "low95": avg - margin, "high95": avg + margin}


def run(store: Store, strategy: Strategy, final: bool = False) -> dict:
    markets = store.markets()
    cut = len(markets) - ceil(len(markets) * HOLDOUT_FRAC)
    out = {"development": summarize(trade_all(store, strategy, markets[:cut])), "holdout_markets": len(markets) - cut}
    if final:
        out["holdout"] = summarize(trade_all(store, strategy, markets[cut:]))
    return out
