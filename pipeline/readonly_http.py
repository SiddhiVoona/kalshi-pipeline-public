"""An HTTP client that can only read. Anything except GET is refused before it is sent."""

from __future__ import annotations

import logging
import random
import time
from typing import Any, Iterator

import requests

log = logging.getLogger("pipeline.http")


class ReadOnlyViolation(RuntimeError):
    """Code tried to send something that could change an account."""


class APIError(RuntimeError):
    pass


class ReadOnlyClient:
    def __init__(self, base_url: str, *, per_second: float = 2, max_retries: int = 5,
                 session: Any = None, sleep=time.sleep):
        self.base_url = base_url.rstrip("/")
        self.max_retries, self._gap, self._sleep = max_retries, 1 / per_second, sleep
        self._session = session or requests.Session()
        self._last = float("-inf")

    def request(self, method: str, path: str, params: dict | None = None) -> dict:
        if method.upper() != "GET":
            raise ReadOnlyViolation(f"{method} {path} refused: this client only reads.")
        for attempt in range(self.max_retries + 1):
            self._sleep(max(0.0, self._last + self._gap - time.monotonic()))
            self._last = time.monotonic()
            try:
                reply = self._session.request("GET", self.base_url + path, params=params, timeout=30)
            except (requests.ConnectionError, requests.Timeout) as exc:
                problem = type(exc).__name__
            else:
                if reply.status_code == 200:
                    return reply.json()
                problem = f"HTTP {reply.status_code}"
                if reply.status_code != 429 and reply.status_code < 500:
                    raise APIError(f"{problem} for {path}")  # our mistake: retrying won't help
            if attempt < self.max_retries:
                delay = min(60.0, 0.5 * 2 ** attempt) * random.uniform(0.75, 1.25)
                log.warning("%s on %s; trying again in %.1fs", problem, path, delay)
                self._sleep(delay)
        raise APIError(f"{problem} for {path} after {self.max_retries + 1} tries")

    def pages(self, path: str, key: str, params: dict | None = None) -> Iterator[dict]:
        """Every item under `key`, following the cursor. Stops if a cursor ever repeats."""
        params, seen = dict(params or {}), set()
        while True:
            data = self.request("GET", path, params)
            yield from data.get(key) or []
            cursor = data.get("cursor")
            if not cursor or cursor in seen:
                return
            seen.add(cursor)
            params["cursor"] = cursor
