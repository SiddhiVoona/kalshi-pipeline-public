"""Kalshi's published fee for taking an offer: 7% x contracts x price x (1 - price), rounded up.

Source: https://kalshi.com/docs/kalshi-fee-schedule.pdf (some series use a different rate).
Decimals, not floats: rounding up a float can add a step that isn't there.
"""

from __future__ import annotations

from decimal import ROUND_CEILING, Decimal

RATE = Decimal("0.07")
STEP = Decimal("0.0001")


def taker_fee(price: Decimal, contracts: Decimal) -> Decimal:
    if not 0 < price < 1:
        raise ValueError("price must be between 0 and 1 dollars")
    cost = price * contracts
    total = cost + RATE * contracts * price * (1 - price)
    return (total / STEP).to_integral_value(rounding=ROUND_CEILING) * STEP - cost
