"""Order handling. In this public version the only exchange is a fake one.

The rule that matters most: if the reply to an order is lost, stop. The order may or may
not have gone through. Sending it again could buy twice.
"""

from __future__ import annotations

import uuid
from decimal import Decimal
from typing import Protocol

from .journal import Journal
from .risk import OrderBlocked, RiskGate


class NoReply(Exception):
    """The exchange never confirmed what happened to the order."""


class Exchange(Protocol):
    def send(self, order: dict) -> dict:
        """Returns {"filled": contracts}. Raises NoReply when the outcome is unknown."""


class FakeExchange:
    """Fills everything, or loses the reply when told to. It connects to nothing."""

    def __init__(self, lose_replies: bool = False):
        self.lose_replies, self.received = lose_replies, []

    def send(self, order: dict) -> dict:
        self.received.append(order)
        if self.lose_replies:
            raise NoReply("timed out")
        return {"filled": order["contracts"]}


class OrderManager:
    def __init__(self, exchange: Exchange, gate: RiskGate, journal: Journal, armed: bool = False):
        self.exchange, self.gate, self.journal, self.armed = exchange, gate, journal, armed

    def buy(self, ticker: str, side: str, price: Decimal, contracts: int) -> dict:
        """Returns {"sent": bool, "filled": contracts}. Raises OrderBlocked if a rule says no."""
        if side not in ("yes", "no") or not 0 < price < 1 or contracts < 1:
            raise ValueError("bad order")
        order = {"id": str(uuid.uuid4()), "ticker": ticker, "side": side, "price": price, "contracts": contracts}
        cost = price * contracts
        try:
            self.gate.check(ticker, cost)
        except OrderBlocked as exc:
            self.journal.write("blocked", order=order, reason=str(exc))
            raise
        if not self.armed:
            self.journal.write("dry_run", order=order)
            return {"sent": False, "filled": 0}
        self.gate.reserve(cost)
        self.journal.write("sending", order=order)  # written first, so a crash still leaves a trace
        try:
            reply = self.exchange.send(order)
        except NoReply as exc:
            self.gate.halt(f"no reply for order {order['id']}")
            self.journal.write("halted", order=order, reason=str(exc))
            raise OrderBlocked(self.gate.halted) from exc
        self.journal.write("filled", order=order, filled=reply["filled"])
        return {"sent": True, "filled": reply["filled"]}
