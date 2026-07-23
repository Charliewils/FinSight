"""训练一个"训练数据（股票池 + train/val/test 时间边界）与 StockMixer 完全对齐"
的 LightGBM 候选模型（默认 model_id=lgbm_v4，status=候选，不影响当前已部署的
生产模型 lgbm_v3）。

对齐范围（用户确认的口径）：
  - 股票池：StockMixer 过滤后的那一批具体股票代码（上市年限 + 停牌覆盖率过滤后，
    约 276~280 只），不是简单换个 pool 参数。
  - 时间窗口：固定单次切分（不用生产的 walk-forward），train/val/test 三段边界
    直接复用 StockMixer 的切分结果——同一批训练历史、同一个早停验证窗口、
    同一个最终测试窗口。
  - 部署范围：默认注册为"候选"状态，不自动替换生产 lgbm_v3；确认效果后可以用
    `--status 已部署` 重跑一次直接切换生产。

实现细节：StockMixer 数据准备（拿股票池+时间边界）和 LightGBM 训练分别跑在两个
独立子进程里，原因同 `run_benchmark.py`（PyTorch + LightGBM 同进程在 macOS 上
会因 OpenMP 运行时冲突 segfault）。

用法:
  .venv/bin/python scripts/panel/train_lgbm_aligned.py
  .venv/bin/python scripts/panel/train_lgbm_aligned.py --model-id lgbm_v4 --status 候选
  .venv/bin/python scripts/panel/train_lgbm_aligned.py --status 已部署   # 确认效果后直接替换生产
"""
from __future__ import annotations

import argparse
import json
import logging
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from backend.config import CACHE_DIR

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

SCRIPT_DIR = Path(__file__).resolve().parent


def main():
    p = argparse.ArgumentParser(description="训练与 StockMixer 训练数据对齐的 LightGBM 候选模型")
    p.add_argument("--pool", default="csi300", choices=["csi300", "csi500", "csi800"])
    p.add_argument("--max-stocks", type=int, default=None, help="调试用：限制股票数量")
    p.add_argument("--lookback", type=int, default=16)
    p.add_argument("--label-horizon", type=int, default=5)
    p.add_argument("--model-id", default="lgbm_v4")
    p.add_argument("--top-k", type=int, default=30)
    p.add_argument("--status", default="候选", choices=["候选", "已部署"],
                   help="候选（默认，不影响生产）/ 已部署（直接替换当前生产 lgbm_v3）")
    args = p.parse_args()

    tmp_dir = CACHE_DIR / "models_experimental" / "_benchmark_tmp"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    universe_path = tmp_dir / "aligned_universe.json"
    result_path = tmp_dir / "aligned_lgbm_result.json"

    logger.info("=== [1/2] 子进程获取 StockMixer 股票池 + train/val/test 时间边界（不训练，仅数据准备） ===")
    universe_cmd = [
        sys.executable, str(SCRIPT_DIR / "_bm_get_universe.py"),
        "--pool", args.pool,
        "--lookback", str(args.lookback),
        "--label-horizon", str(args.label_horizon),
        "--out", str(universe_path),
    ]
    if args.max_stocks:
        universe_cmd += ["--max-stocks", str(args.max_stocks)]
    subprocess.run(universe_cmd, check=True)

    info = json.loads(universe_path.read_text())
    logger.info("对齐股票池: %d 只 | train %s~%s | val %s~%s | test %s~%s",
                len(info["codes"]), info["train_start"], info["train_end"],
                info["val_start"], info["val_end"], info["test_start"], info["test_end"])

    logger.info("=== [2/2] 子进程训练对齐版 LightGBM 候选模型并注册（status=%s） ===", args.status)
    if args.status == "已部署":
        logger.warning("即将直接替换当前生产模型 lgbm_v3！")
    lgbm_cmd = [
        sys.executable, str(SCRIPT_DIR / "_bm_train_lgbm_candidate.py"),
        "--universe-file", str(universe_path),
        "--horizon", str(args.label_horizon),
        "--model-id", args.model_id,
        "--top-k", str(args.top_k),
        "--status", args.status,
        "--out", str(result_path),
    ]
    subprocess.run(lgbm_cmd, check=True)

    result = json.loads(result_path.read_text())
    m = result["metrics"]
    print(f"\n=== {result['model_id']}（训练数据与 StockMixer 对齐，status={args.status}） ===")
    print(f"  测试窗口: {info['test_start']} ~ {info['test_end']}")
    print(f"  RankIC={m['rank_ic_mean']:.4f}  ICIR={m['icir']:.3f}  "
         f"Sharpe={m['sharpe']:.3f}  年化收益={m['annual_return']:.2%}  最大回撤={m['max_drawdown']:.2%}")
    print(f"  已注册到 data_cache/models/registry.json（model_id={result['model_id']}, status={args.status}）")


if __name__ == "__main__":
    main()
