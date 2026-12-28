"""Hard limits, checked before every order. The strategy can't change or skip them."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal


class OrderBlocked(RuntimeError):
    """A safety rule refused the order."""


@dataclass(frozen=True)
class Limits:
    """Every number here is invented for the demo. They are not the limits I use."""
    max_order_cost: Decimal = Decimal("5")
    max_orders: int = 3
    max_total_cost: Decimal = Decimal("10")
    allowed_series: tuple[str, ...] = ("DEMO",)


@dataclass
class RiskGate:
    limits: Limits
    orders: int = 0
    total_cost: Decimal = Decimal(0)
    halted: str | None = None

    def check(self, ticker: str, cost: Decimal) -> None:
        if self.halted:
            raise OrderBlocked(f"halted: {self.halted}")
        if ticker.split("-")[0] not in self.limits.allowed_series:
            raise OrderBlocked(f"{ticker} is not in an allowed series")
        if cost <= 0:
            raise OrderBlocked("order has no cost")
        if cost > self.limits.max_order_cost:
            raise OrderBlocked("over the cost limit for one order")
        if self.orders >= self.limits.max_orders:
            raise OrderBlocked("order count limit reached")
        if self.total_cost + cost > self.limits.max_total_cost:
            raise OrderBlocked("total cost limit reached")

    def reserve(self, cost: Decimal) -> None:
        """Counted before sending, so an order with a lost reply still uses up its budget."""
        self.orders += 1
        self.total_cost += cost

    def halt(self, reason: str) -> None:
        """There is no un-halt. A person has to look and start again."""
        self.halted = self.halted or reason
