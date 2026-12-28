# Kalshi pipeline

A research pipeline for prediction markets. It collects prices, backtests trading ideas after fees, and puts every order through hard safety limits. Kalshi is a US exchange where you trade yes-or-no questions, such as whether it will rain tomorrow.

**This is a cleaned public version.** I removed the private parts: my trading rules, the markets I trade, my limits, my results and my data. The strategy here is a **dummy that flips a coin**, the prices are made up, and the only exchange it can send orders to is a fake one.

## Why I built it
It's easy to find a trading rule that looks good on old prices. I wanted a system that makes it hard to fool myself, and that stays safe when something goes wrong.

## How it works

```
public market data ──► SQLite ──► backtest ──► strategy ──► risk checks ──► orders
   read-only client               after fees,   (dummy)      hard limits     fake exchange
                                  newest 20%                      │              │
                                  sealed                          └── journal ◄──┘
```

| File | What it does |
| --- | --- |
| `pipeline/readonly_http.py` | Reads data and refuses to do anything else. Retries outages, not mistakes |
| `pipeline/kalshi.py` | Turns Kalshi's public market data into simple rows |
| `pipeline/storage.py` | Saves everything in one SQLite file. Any pull can be rerun safely |
| `pipeline/fees.py` | Kalshi's published fee formula, with exact rounding |
| `pipeline/backtest.py` | Tests a strategy after the spread and fees, with the newest 20% of markets sealed |
| `pipeline/strategy.py` | **The dummy strategy.** A coin flip |
| `pipeline/risk.py` | Limits on cost, order count and allowed markets. Every number is invented |
| `pipeline/orders.py` | Sends orders, and stops for good if a reply is lost |
| `pipeline/journal.py` | Logs every step and hides anything that looks like a credential |
| `pipeline/synthetic.py` | Made-up markets with fair prices, so nothing can have a real edge |

Four rules shape the design:

- **Reading and trading are separate.** The data client can't send an order.
- **Nothing is sent by default.** Orders are dry runs unless a person arms the system.
- **A lost reply stops everything.** The order may have gone through, so sending it again could buy twice.
- **The strategy can't see the future.** It gets only prices that existed when it had to decide, and never the result.

## What broke
- **A backtest used information I couldn't have had.** I kept only markets that closed on schedule, but you can't know that ahead of time. The filter was quietly picking winners. A review caught it, and I logged the test as a fail.
- **A rule passed, then lost money.** It looked good on older markets and failed on the newest ones I had sealed away. Without that sealed set I would have believed it.
- **Live data wouldn't connect on my Mac.** Some Python installs come without the certificates needed for secure connections. The full version supplies its own.

## What I learned
- Fees and the spread decide most ideas. A rule that wins at the midpoint can lose at the price you'd really pay.
- Write the test down before looking at the data, and keep the failures on record.
- Decide what happens when you don't know what happened. For orders, the safe answer is to stop and get a person.

## How to run it
You need Python 3.10 or newer. There is no key to set up.

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python scripts/demo.py   # the whole pipeline on made-up data, offline
.venv/bin/python -m pytest         # run the tests, offline
```

To save real finished markets, pick any series ticker from Kalshi's website:

```bash
.venv/bin/python scripts/pull_markets.py SERIES_TICKER
```

That reads public data only and saves it to `data/`, which git ignores.

## What is not here
The private version also records live order books and connects to a second exchange. This version can't place a real order: it has no code for signing in or trading. It's a software project, not investment advice, and the demo numbers say nothing about my results.

I built this with Claude Code, which wrote much of the code and text under my direction.
