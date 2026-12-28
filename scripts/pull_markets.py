"""Save the newest finished markets of one Kalshi series you choose. Reads public data only.

    python scripts/pull_markets.py SERIES_TICKER [--max 200]
"""

import argparse
import sys
from itertools import islice
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from pipeline.kalshi import PUBLIC_API, settled_markets  # noqa: E402
from pipeline.readonly_http import ReadOnlyClient  # noqa: E402
from pipeline.storage import Store  # noqa: E402

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("series")
    ap.add_argument("--max", type=int, default=200)
    args = ap.parse_args()
    (ROOT / "data").mkdir(exist_ok=True)
    rows = islice(settled_markets(ReadOnlyClient(PUBLIC_API), args.series), args.max)
    print(f"saved {Store(ROOT / 'data' / 'markets.sqlite').save_markets(rows)} markets to data/markets.sqlite")
