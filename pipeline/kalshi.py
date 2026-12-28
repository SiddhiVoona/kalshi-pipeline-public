"""Reads finished markets from Kalshi's documented public API. No key is needed.

Docs: https://docs.kalshi.com
"""

from __future__ import annotations

from datetime import datetime
from typing import Iterator

from .readonly_http import ReadOnlyClient

PUBLIC_API = "https://external-api.kalshi.com/trade-api/v2"


def unix(iso: str) -> int:
    return int(datetime.fromisoformat(iso.replace("Z", "+00:00")).timestamp())


def to_row(raw: dict) -> dict:
    """Keep only the fields the rest of the pipeline uses, with times as unix seconds."""
    return {"ticker": raw["ticker"], "series": raw["ticker"].split("-")[0],
            "open_ts": unix(raw["open_time"]), "close_ts": unix(raw["close_time"]),
            "result": raw.get("result") or None}


def settled_markets(client: ReadOnlyClient, series: str) -> Iterator[dict]:
    for raw in client.pages("/markets", "markets", {"series_ticker": series, "status": "settled", "limit": 200}):
        yield to_row(raw)
