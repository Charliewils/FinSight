"""训练 LightGBM（或 HistGBM 回退）并注册模型。

用法:
  .venv/bin/python scripts/panel/train_lgbm.py
  .venv/bin/python scripts/panel/train_lgbm.py --max-stocks 80
"""
from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from backend.panel.predict.train import run_training

logging.basicConfig(level=logging.INFO,
                    format="%(asctime)s %(levelname)s %(message)s")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--max-stocks", type=int, default=None)
    p.add_argument("--model-id", type=str, default=None)
    p.add_argument("--top-k", type=int, default=30)
    args = p.parse_args()
    result = run_training(max_stocks=args.max_stocks, model_id=args.model_id,
                          top_k=args.top_k)
    print(json.dumps({
        "model_id": result["model_id"],
        "backend": result["backend"],
        "metrics": result["metrics"],
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
