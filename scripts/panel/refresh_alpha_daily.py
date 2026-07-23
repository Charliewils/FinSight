#!/usr/bin/env python
"""手动触发 Alpha 日终刷新（增量行情 + 推理落库）。

用法:
  .venv/bin/python scripts/panel/refresh_alpha_daily.py
  .venv/bin/python scripts/panel/refresh_alpha_daily.py --max 20          # 先小规模验证
  .venv/bin/python scripts/panel/refresh_alpha_daily.py --skip-download   # 仅推理
"""
from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from backend.panel.predict.jobs import run_daily_alpha_refresh

logging.basicConfig(level=logging.INFO,
                    format="%(asctime)s %(levelname)s %(message)s")


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--max", type=int, default=None, help="最多更新股票数（调试用）")
    p.add_argument("--top-k", type=int, default=30)
    p.add_argument("--sleep", type=float, default=0.25)
    p.add_argument("--skip-download", action="store_true")
    args = p.parse_args()

    result = run_daily_alpha_refresh(
        max_stocks=args.max,
        top_k=args.top_k,
        sleep_s=args.sleep,
        skip_download=args.skip_download,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
