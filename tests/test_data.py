import pytest
import requests

from pipeline.kalshi import to_row
from pipeline.readonly_http import APIError, ReadOnlyClient, ReadOnlyViolation
from pipeline.storage import Store


class Reply:
    def __init__(self, status, data=None):
        self.status_code, self._data = status, data or {}

    def json(self):
        return self._data


class FakeSession:
    def __init__(self, *replies):
        self.replies, self.calls = list(replies), []

    def request(self, method, url, params=None, timeout=None):
        self.calls.append((method, dict(params or {})))
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply


def client(*replies, **kw):
    session = FakeSession(*replies)
    return ReadOnlyClient("https://example.invalid", session=session, sleep=lambda s: None, **kw), session


@pytest.mark.parametrize("method", ["POST", "PUT", "PATCH", "DELETE", "post"])
def test_anything_but_get_is_refused_before_sending(method):
    c, session = client(Reply(200))
    with pytest.raises(ReadOnlyViolation):
        c.request(method, "/orders")
    assert session.calls == []


def test_retries_outages_but_not_our_own_mistakes():
    c, session = client(Reply(500), requests.Timeout(), Reply(429), Reply(200, {"ok": 1}))
    assert c.request("GET", "/x") == {"ok": 1} and len(session.calls) == 4
    c, session = client(Reply(404), Reply(200))
    with pytest.raises(APIError, match="404"):
        c.request("GET", "/x")
    assert len(session.calls) == 1


def test_gives_up_eventually():
    c, session = client(*[Reply(503)] * 3, max_retries=2)
    with pytest.raises(APIError, match="3 tries"):
        c.request("GET", "/x")


def test_pages_follow_the_cursor_and_stop_if_it_repeats():
    c, session = client(Reply(200, {"items": [1], "cursor": "a"}), Reply(200, {"items": [2], "cursor": "a"}))
    assert list(c.pages("/x", "items")) == [1, 2]
    assert session.calls[1][1]["cursor"] == "a"


MARKET = {"ticker": "DEMO-1", "open_time": "2026-01-01T00:00:00Z", "close_time": "2026-01-01T01:00:00Z", "result": "yes"}


def test_saving_twice_updates_instead_of_duplicating():
    store, row = Store(), to_row(MARKET)
    store.save_markets([{**row, "result": None}])
    assert store.markets() == []  # not settled yet
    store.save_markets([row])
    store.save_markets([row])
    assert [m["result"] for m in store.markets()] == ["yes"]
    assert row["close_ts"] - row["open_ts"] == 3600


def test_candles_after_the_cutoff_are_never_returned():
    store = Store()
    store.save_candles([{"ticker": "DEMO-1", "end_ts": t, "yes_bid": 0.4, "yes_ask": 0.5} for t in (60, 120, 180)])
    assert [c["end_ts"] for c in store.candles("DEMO-1", until=120)] == [60, 120]
