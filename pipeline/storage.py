"""One SQLite file. Saving the same row twice updates it, so any pull can be rerun safely."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Iterable

SCHEMA = """
CREATE TABLE IF NOT EXISTS markets (
    ticker TEXT PRIMARY KEY, series TEXT NOT NULL,
    open_ts INTEGER NOT NULL, close_ts INTEGER NOT NULL,
    result TEXT CHECK (result IN ('yes', 'no'))
);
CREATE TABLE IF NOT EXISTS candles (
    ticker TEXT NOT NULL, end_ts INTEGER NOT NULL,
    yes_bid REAL NOT NULL, yes_ask REAL NOT NULL,
    PRIMARY KEY (ticker, end_ts)
);
"""


class Store:
    def __init__(self, path: str | Path = ":memory:"):
        self.db = sqlite3.connect(str(path))
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA)

    def save_markets(self, rows: Iterable[dict]) -> int:
        return self._save("INSERT INTO markets VALUES (:ticker, :series, :open_ts, :close_ts, :result) "
                          "ON CONFLICT (ticker) DO UPDATE SET open_ts = excluded.open_ts, "
                          "close_ts = excluded.close_ts, result = excluded.result", rows)

    def save_candles(self, rows: Iterable[dict]) -> int:
        return self._save("INSERT INTO candles VALUES (:ticker, :end_ts, :yes_bid, :yes_ask) "
                          "ON CONFLICT (ticker, end_ts) DO UPDATE SET yes_bid = excluded.yes_bid, "
                          "yes_ask = excluded.yes_ask", rows)

    def _save(self, sql: str, rows: Iterable[dict]) -> int:
        rows = list(rows)
        with self.db:  # all rows or none
            self.db.executemany(sql, rows)
        return len(rows)

    def markets(self) -> list[dict]:
        """Settled markets, oldest first."""
        return [dict(r) for r in self.db.execute(
            "SELECT * FROM markets WHERE result IS NOT NULL ORDER BY close_ts, ticker")]

    def candles(self, ticker: str, until: int) -> list[dict]:
        """Candles that had ended by `until`. The time limit is required on purpose."""
        return [dict(r) for r in self.db.execute(
            "SELECT * FROM candles WHERE ticker = ? AND end_ts <= ? ORDER BY end_ts", (ticker, until))]
