from decimal import Decimal

import pytest

from pipeline.journal import Journal
from pipeline.orders import FakeExchange, OrderManager
from pipeline.risk import Limits, OrderBlocked, RiskGate

P = Decimal("0.40")


@pytest.fixture
def make(tmp_path):
    def _make(armed=True, lose_replies=False, **limits):
        journal = Journal(tmp_path / "logs" / "journal.jsonl")
        return OrderManager(FakeExchange(lose_replies), RiskGate(Limits(**limits)), journal, armed=armed)
    return _make


def events(manager):
    return [row["event"] for row in manager.journal.read()]


def test_unarmed_sends_nothing(make):
    m = make(armed=False)
    assert m.buy("DEMO-1", "yes", P, 5) == {"sent": False, "filled": 0}
    assert m.exchange.received == [] and events(m) == ["dry_run"]


def test_a_filled_order_is_logged_before_and_after(make):
    m = make()
    assert m.buy("DEMO-1", "yes", P, 5) == {"sent": True, "filled": 5}
    assert events(m) == ["sending", "filled"]


@pytest.mark.parametrize("ticker, contracts, reason", [
    ("DEMO-1", 50, "one order"), ("OTHER-1", 5, "allowed series"), ("DEMOX-1", 5, "allowed series")])
def test_limits_block_before_sending(make, ticker, contracts, reason):
    m = make()
    with pytest.raises(OrderBlocked, match=reason):
        m.buy(ticker, "yes", P, contracts)
    assert m.exchange.received == [] and events(m) == ["blocked"]


def test_order_count_and_total_cost_limits(make):
    m = make(max_orders=2)
    m.buy("DEMO-1", "yes", P, 1), m.buy("DEMO-1", "no", P, 1)
    with pytest.raises(OrderBlocked, match="count"):
        m.buy("DEMO-1", "yes", P, 1)
    m = make(max_total_cost=Decimal("3"))
    m.buy("DEMO-1", "yes", P, 5)
    with pytest.raises(OrderBlocked, match="total cost"):
        m.buy("DEMO-1", "yes", P, 5)


def test_a_lost_reply_stops_everything_and_is_never_resent(make):
    m = make(lose_replies=True)
    with pytest.raises(OrderBlocked, match="no reply"):
        m.buy("DEMO-1", "yes", P, 5)
    m.exchange.lose_replies = False  # even once the exchange recovers
    with pytest.raises(OrderBlocked, match="halted"):
        m.buy("DEMO-2", "yes", P, 1)
    assert len(m.exchange.received) == 1
    assert m.gate.total_cost == Decimal("2.0")  # the lost order still counts
    assert events(m) == ["sending", "halted", "blocked"]


@pytest.mark.parametrize("side, price, contracts", [("maybe", P, 1), ("yes", Decimal(0), 1), ("yes", Decimal(1), 1), ("yes", P, 0)])
def test_nonsense_orders_are_rejected(make, side, price, contracts):
    with pytest.raises(ValueError):
        make().buy("DEMO-1", side, price, contracts)


def test_journal_hides_credentials(tmp_path):
    j = Journal(tmp_path / "j.jsonl")
    j.write("request", headers={"Api-Key": "made-up-value", "nested": [{"access_token": "made-up-value"}]}, ticker="DEMO-1")
    assert "made-up-value" not in j.path.read_text() and j.read()[0]["ticker"] == "DEMO-1"
