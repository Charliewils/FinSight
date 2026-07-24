"""训练（可选跳过）StockMixer 并把权重正式部署为线上 `/alpha` 推荐模型。

与 `train_stockmixer.py` 的区别：`train_stockmixer.py` 只做训练 + 在测试集上打印
指标，产出的权重存在 `data_cache/models_experimental/stockmixer_best.pt`，不接入
线上推理（`registry.register_experimental_model`，`servable=False`）。本脚本训练
完成后额外把权重复制到生产 `MODEL_DIR` 并写入 `registry.json`（`servable=True`），
之后前端「每日 Alpha 推荐」页面即可选择这个模型 ID 打分。

安全默认行为：`--status 已部署`（默认）不会无脑顶替当前线上激活模型——会先按
`--compare-metric`（默认 RankIC）跟当前激活模型比一次，新模型更差就自动降级为
"候选"（不影响线上推荐），避免"训练随机性导致运气差的一次训练意外顶替运气好的
上一次"。确认要切换用 `--force-deploy`，或者用 `promote_best_model.py` 在多个
候选之间显式选择。

用法:
  .venv/bin/python scripts/panel/deploy_stockmixer.py
  .venv/bin/python scripts/panel/deploy_stockmixer.py --max-stocks 60 --epochs 30   # 调试用小样本
  .venv/bin/python scripts/panel/deploy_stockmixer.py --status 候选                  # 只登记不设为线上激活模型
  .venv/bin/python scripts/panel/deploy_stockmixer.py --skip-training                # 复用上次训练产出的 checkpoint
  .venv/bin/python scripts/panel/deploy_stockmixer.py --n-seeds 5                    # 5-seed 等权集成（更稳，指标通常更好，训练耗时约 5 倍）
  .venv/bin/python scripts/panel/deploy_stockmixer.py --seeds 42,43,44,45,46         # 显式指定种子列表
"""
from __future__ import annotations

# 必须在 import torch（间接经由下方模块导入）之前设置，使 MPS 不支持的算子自动
# fallback 到 CPU，而不是抛异常中断训练。
import os

os.environ.setdefault("PYTORCH_ENABLE_MPS_FALLBACK", "1")

import argparse
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from backend.panel.predict.experimental.report import EXPERIMENTAL_DIR
from backend.panel.predict.experimental.stockmixer.config import StockMixerConfig
from backend.panel.predict.experimental.stockmixer.train import run_stockmixer, run_stockmixer_multiseed
from backend.panel.predict.stockmixer_infer import deploy_stockmixer_checkpoint

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)


def main():
    p = argparse.ArgumentParser(description="训练并部署 StockMixer 为线上 Alpha 推荐模型")
    p.add_argument("--pool", default="csi300", choices=["csi300", "csi500", "csi800"])
    p.add_argument("--max-stocks", type=int, default=None, help="调试用：限制股票数量")
    p.add_argument("--lookback", type=int, default=16)
    p.add_argument("--label-horizon", type=int, default=5,
                  help="预测目标前瞻天数（默认5，与线上 LightGBM 的 PREDICT_HORIZON 对齐口径）")
    p.add_argument("--epochs", type=int, default=60)
    p.add_argument("--batch-size", type=int, default=8)
    p.add_argument("--use-fundamentals", action="store_true")
    p.add_argument("--device", default=None, choices=[None, "mps", "cuda", "cpu"])
    p.add_argument("--seed", type=int, default=42, help="仅单 seed 模式（未传 --seeds/--n-seeds>1）生效")
    p.add_argument("--seeds", type=str, default=None,
                  help="逗号分隔的随机种子列表，例如 '42,43,44,45,46'；传了就走多 seed 等权集成部署，"
                       "覆盖 --seed/--n-seeds")
    p.add_argument("--n-seeds", type=int, default=1,
                  help="未传 --seeds 时，生成的随机种子个数（从 --seed 起连续+1）；"
                       "1=单 seed（默认，兼容旧行为），>1 走多 seed 等权集成（见 run_benchmark.py "
                       "实测：5-seed 集成的 RankIC/Sharpe 通常明显优于单 seed，训练耗时也约等于 N 倍）")
    p.add_argument("--skip-training", action="store_true",
                  help="不重新训练，直接部署上一次训练产出的 checkpoint"
                       "（单 seed 用 stockmixer_best.pt，多 seed 用 stockmixer_multiseed_best.pt）")
    p.add_argument("--model-id", default=None, help="留空自动生成 stockmixer_YYYYMMDD_HHMM")
    p.add_argument("--status", default="已部署", choices=["已部署", "候选"],
                  help="已部署=尝试成为 /alpha 默认激活模型（默认会先跟当前激活模型比指标，"
                       "更差就自动降级为候选，不强制顶替，见 --compare-metric/--force-deploy）；"
                       "候选=只注册、不影响当前线上激活模型")
    p.add_argument("--compare-metric", default="rank_ic",
                  choices=["ic", "rank_ic", "icir", "sharpe", "annual_return"],
                  help="--status 已部署 时，用哪个指标跟当前线上激活模型比较（默认 RankIC）")
    p.add_argument("--force-deploy", action="store_true",
                  help="跳过与当前线上激活模型的指标比较，无条件按 --status 执行"
                       "（训练波动是正常的，默认不建议用这个，除非你已经用其它方式确认过要切换）")
    args = p.parse_args()

    if args.seeds:
        seeds = tuple(int(s.strip()) for s in args.seeds.split(",") if s.strip())
    elif args.n_seeds > 1:
        seeds = tuple(args.seed + i for i in range(args.n_seeds))
    else:
        seeds = None  # 单 seed 模式

    is_multiseed = seeds is not None
    ckpt_path = EXPERIMENTAL_DIR / ("stockmixer_multiseed_best.pt" if is_multiseed else "stockmixer_best.pt")

    report = None
    if not args.skip_training:
        cfg = StockMixerConfig(
            pool=args.pool, max_stocks=args.max_stocks, lookback=args.lookback,
            label_horizon=args.label_horizon, epochs=args.epochs, batch_size=args.batch_size,
            use_fundamentals=args.use_fundamentals, device=args.device,
            seed=args.seed if not is_multiseed else seeds[0],
        )
        if is_multiseed:
            logger.info("多 seed 等权集成部署：seeds=%s（共 %d 个，训练耗时约为单 seed 的 %d 倍）",
                       seeds, len(seeds), len(seeds))
            report = run_stockmixer_multiseed(cfg, seeds=seeds)
        else:
            report = run_stockmixer(cfg)
    else:
        logger.info("跳过训练，直接部署已有 checkpoint: %s", ckpt_path)

    if not ckpt_path.exists():
        raise FileNotFoundError(f"未找到 checkpoint: {ckpt_path}，请先运行一次训练（去掉 --skip-training）")

    metrics = None
    if report:
        metrics = report.get("ensemble_metrics") if is_multiseed else report.get("test_metrics")
    extra = {"seeds": list(seeds)} if is_multiseed else None
    meta = deploy_stockmixer_checkpoint(
        ckpt_path, model_id=args.model_id, metrics=metrics, status=args.status, extra=extra,
        compare_metric=args.compare_metric, force=args.force_deploy,
    )
    logger.info("部署完成: model_id=%s status=%s IC=%.4f RankIC=%.4f",
               meta["model_id"], meta["status"], meta.get("ic") or 0, meta.get("rank_ic") or 0)
    if args.status == "已部署" and meta["status"] != "已部署":
        print(f"\n⚠️  StockMixer 已注册但**未**自动上线: model_id={meta['model_id']} "
             f"status={meta['status']}（{meta.get('n_seeds', 1)}-seed）")
        print(f"   原因：{args.compare_metric} 不如当前线上激活模型，为避免"
             f"「运气差的一次训练顶替运气好的上一次」默认不强制切换。")
        print("   确认要切换可以用：.venv/bin/python scripts/panel/promote_best_model.py "
             f"--candidates <当前激活model_id>,{meta['model_id']} --metric {args.compare_metric}")
    else:
        print(f"\n✅ StockMixer 已部署: model_id={meta['model_id']} status={meta['status']}"
             f"（{meta.get('n_seeds', 1)}-seed）")
        print("   前端「每日 Alpha 推荐」页面刷新后即可在模型下拉框中选择该模型。")


if __name__ == "__main__":
    main()
