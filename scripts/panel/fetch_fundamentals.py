"""下载基本面因子（ROE/营收增速等，akshare 逐股票，较慢）到 data_cache/universe/fundamentals/。

用法:
  .venv/bin/python scripts/panel/fetch_fundamentals.py --max 60      # 先验证一小批
  .venv/bin/python scripts/panel/fetch_fundamentals.py               # 全量（较慢，建议后台跑）
"""
from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from backend.panel.predict.fundamentals import download_fundamentals
from backend.panel.predict.universe import list_available_codes

logging.basicConfig(level=logging.INFO,
                    format="%(asctime)s %(levelname)s %(message)s")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--max", type=int, default=None, help="最多下载股票数")
    p.add_argument("--sleep", type=float, default=0.5)
    p.add_argument("--start-year", type=str, default="2017")
    args = p.parse_args()

    codes = list_available_codes()  # 复用已有 OHLCV 股票池
    if args.max:
        codes = codes[:args.max]
    print(f"目标股票数: {len(codes)}")
    stats = download_fundamentals(codes, start_year=args.start_year, sleep_s=args.sleep)
    print("DOWNLOAD_DONE", stats)


if __name__ == "__main__":
    main()
