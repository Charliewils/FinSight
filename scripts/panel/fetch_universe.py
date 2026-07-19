"""下载沪深300 成分股前复权日线到 data_cache/universe/ohlcv/（断点续传）。

用法:
  .venv/bin/python scripts/panel/fetch_universe.py            # 全量约 300 只
  .venv/bin/python scripts/panel/fetch_universe.py --max 80   # 先拉 80 只快速验证
"""
from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from backend.panel.predict.universe import download_universe, fetch_csi300_constituents

logging.basicConfig(level=logging.INFO,
                    format="%(asctime)s %(levelname)s %(message)s")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--max", type=int, default=None, help="最多下载股票数")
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
