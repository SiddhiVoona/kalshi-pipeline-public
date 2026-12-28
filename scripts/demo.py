"""The whole pipeline on made-up data: store, backtest, risk checks, orders, log. No network."""

import sys
import tempfile
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pipeline.backtest import run  # noqa: E402
from pipeline.journal import Journal  # noqa: E402
from pipeline.orders import FakeExchange, OrderManager  # noqa: E402
from pipeline.risk import Limits, OrderBlocked, RiskGate  # noqa: E402
from pipeline.storage import Store  # noqa: E402
from pipeline.strategy import CoinFlip  # noqa: E402
from pipeline.synthetic import fill_store  # noqa: E402


def attempt(manager: OrderManager, label: str, ticker: str, contracts: int) -> None:
    try:
        got = manager.buy(ticker, "yes", Decimal("0.40"), contracts)
        print(f"  {label:<28} {'filled ' + str(got['filled']) if got['sent'] else 'dry run, nothing sent'}")
    except OrderBlocked as exc:
        print(f"  {label:<28} BLOCKED: {str(exc).split(' for order')[0]}")


if __name__ == "__main__":
    print("MADE-UP DATA, DUMMY STRATEGY. These are not my trading results.\n")
    store = Store()
    fill_store(store)
    r = run(store, CoinFlip())
    d = r["development"]
    print(f"Backtest of a coin flip on {d['trades']} made-up markets ({r['holdout_markets']} more stay sealed)")
    print(f"  average profit per contract  {100 * d['avg_profit']:+.1f} cents "
          f"(95% interval {100 * d['low95']:+.1f} to {100 * d['high95']:+.1f})\n")

    with tempfile.TemporaryDirectory() as folder:
        journal = Journal(Path(folder) / "journal.jsonl")
        print("Orders to a fake exchange")
        attempt(OrderManager(FakeExchange(), RiskGate(Limits()), journal), "not armed", "DEMO-0001", 5)
        armed = OrderManager(FakeExchange(), RiskGate(Limits()), journal, armed=True)
        attempt(armed, "armed", "DEMO-0001", 5)
        attempt(armed, "too expensive", "DEMO-0001", 50)
        attempt(armed, "series not allowed", "OTHER-0001", 5)
        broken = OrderManager(FakeExchange(lose_replies=True), RiskGate(Limits()), journal, armed=True)
        attempt(broken, "reply lost", "DEMO-0001", 5)
        attempt(broken, "next order after that", "DEMO-0002", 5)
        print("\nLogged:", ", ".join(row["event"] for row in journal.read()))
