"""Made-up markets where every price is fair, so no strategy can have a real edge here."""

from __future__ import annotations

import random

from .storage import Store


def fill_store(store: Store, n: int = 500, seed: int = 0) -> None:
    rng = random.Random(seed)
    markets, candles = [], []
    for i in range(n):
        ticker, start = f"DEMO-{i:04d}", 1_700_000_000 + i * 7200
        chance = 0.5
        for minute in range(1, 61):
            step = rng.choice((-0.02, 0.02))
            if 0.05 < chance + step < 0.95:  # up and down are equally likely, so the price stays fair
                chance = chance + step
            candles.append({"ticker": ticker, "end_ts": start + minute * 60,
                            "yes_bid": round(chance - 0.01, 4), "yes_ask": round(chance + 0.01, 4)})
        markets.append({"ticker": ticker, "series": "DEMO", "open_ts": start, "close_ts": start + 3600,
                        "result": "yes" if rng.random() < chance else "no"})
    store.save_markets(markets)
    store.save_candles(candles)
