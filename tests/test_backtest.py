from decimal import Decimal

import pytest

from pipeline.backtest import price_to_buy, run
from pipeline.fees import taker_fee
from pipeline.storage import Store
from pipeline.strategy import CoinFlip
from pipeline.synthetic import fill_store


@pytest.fixture(scope="module")
def store():
    s = Store()
    fill_store(s, n=300)
    return s


def test_fee_matches_the_published_formula_and_rounds_up():
    assert taker_fee(Decimal("0.50"), Decimal(1)) == Decimal("0.0175")
    assert taker_fee(Decimal("0.33"), Decimal(1)) == Decimal("0.0155")  # 0.015477 rounded up
    with pytest.raises(ValueError):
        taker_fee(Decimal(1), Decimal(1))


def test_buying_pays_the_worse_side_of_the_spread():
    candle = {"yes_bid": 0.40, "yes_ask": 0.44}
    assert price_to_buy("yes", candle) == Decimal("0.44")
    assert price_to_buy("no", candle) == Decimal("0.6")


def test_strategy_never_sees_the_result_or_the_future(store):
    class Spy:
        def decide(self, market, candles):
            assert "result" not in market
            assert max(c["end_ts"] for c in candles) <= (market["open_ts"] + market["close_ts"]) // 2
            return "yes"
    assert run(store, Spy())["development"]["trades"] == 240


def test_newest_markets_stay_sealed_until_asked(store):
    seen = []

    class Spy(CoinFlip):
        def decide(self, market, candles):
            seen.append(market["close_ts"])
            return super().decide(market, candles)
    newest = store.markets()[-1]["close_ts"]
    assert "holdout" not in run(store, Spy()) and newest not in seen
    assert run(store, Spy(), final=True)["holdout"]["trades"] == 60 and newest in seen


def test_a_coin_flip_has_no_edge_on_fair_prices():
    s = Store()
    fill_store(s, n=6000, seed=1)
    result = run(s, CoinFlip())["development"]
    assert result["low95"] < 0 and result["avg_profit"] < 0.01
