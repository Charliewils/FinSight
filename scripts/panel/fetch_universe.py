"""下载沪深300 成分股前复权日线到 data_cache/universe/ohlcv/（断点续传）。

用法:
  .venv/bin/python scripts/panel/fetch_universe.py            # 默认前 50 只
  .venv/bin/python scripts/panel/fetch_universe.py --max 30   # 也可用更小股票池验证
"""
from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from backend.panel.predict.universe import download_universe, fetch_csi300_constituents
from backend.panel.config import PANEL_STOCK_LIMIT

logging.basicConfig(level=logging.INFO,
                    format="%(asctime)s %(levelname)s %(message)s")


def main():
    p = argparse.ArgumentParser()
    p.add_argument(
        "--max",
        type=int,
        default=PANEL_STOCK_LIMIT,
        choices=range(5, PANEL_STOCK_LIMIT + 1),
        metavar="5..50",
        help="最多下载股票数（当前演示阶段上限为 50）",
    )
    p.add_argument("--sleep", type=float, default=0.35, help="请求间隔秒")
    p.add_argument("--start", type=str, default="20180101")
    args = p.parse_args()

    cons = fetch_csi300_constituents()
    print(f"成分股 {len(cons)} 只")
    stats = download_universe(max_stocks=args.max, sleep_s=args.sleep, start=args.start)
    print("DOWNLOAD_DONE", stats)
    if stats["downloaded"] + stats["skipped"] < 30:
        sys.exit(1)


if __name__ == "__main__":
    main()
