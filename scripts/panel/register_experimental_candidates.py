"""把 XGBoost / LSTM / StockMixer 三个实验模型登记为「候选」，供「模型实验室」页面
对比查看，**不改变线上已部署模型**（仍是 `lgbm_v3`），也不接入 `/alpha` 在线推理。

背景：`scripts/panel/run_benchmark.py` 产出的 `benchmark_all_models_report.json`
是三者与 StockMixer 唯一可比的口径（同一批 276 只 CSI300、同一个 2026-01-23~
2026-07-23 测试窗口），但这个规模和窗口远小于生产 `lgbm_v3`（800 只、25 折
walk-forward、约 6 年 OOS）。为避免"候选"列表里的数字被误当成同等规模的比较，
这里统一用这份对齐口径的指标登记，并在 model_id / type 里显式标注"对照口径"，
不使用 XGBoost/LSTM 各自更大规模但方法论不完全一致的早期基线报告。

用法:
  .venv/bin/python scripts/panel/register_experimental_candidates.py
  .venv/bin/python scripts/panel/register_experimental_candidates.py --dry-run   # 只打印不写入
"""
from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from backend.config import CACHE_DIR
from backend.panel.predict.registry import register_experimental_model

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

REPORT_PATH = CACHE_DIR / "models_experimental" / "benchmark_all_models_report.json"

# (model_id, type 标签, benchmark_all_models_report.json 里的 key)
CANDIDATES = [
    ("xgboost_aligned_v1", "XGBoost（候选/对照口径）", "xgboost"),
    ("lstm_aligned_v1", "LSTM（候选/对照口径）", "lstm"),
    ("stockmixer_5seed_v1", "StockMixer（候选/5-seed集成）", "stockmixer"),
]


def main():
    p = argparse.ArgumentParser(description="登记实验模型为候选（不影响线上部署）")
    p.add_argument("--dry-run", action="store_true", help="只打印将要登记的内容，不实际写入 registry.json")
    args = p.parse_args()

    if not REPORT_PATH.exists():
        raise FileNotFoundError(
            f"找不到 {REPORT_PATH}，请先跑 scripts/panel/run_benchmark.py 产出四模型对齐报告"
        )
    report = json.loads(REPORT_PATH.read_text())
    common = report["common_universe"]
    test_window = report["test_window"]
    n_codes = report["n_codes_common"]

    for model_id, type_label, key in CANDIDATES:
        m = common[key]
        extra = {
            "n_stocks": n_codes,
            "n_days": m.get("n_days"),
            "test_window": test_window,
            "notes": (
                f"评估口径：{n_codes} 只 CSI300 交集、单一测试窗口 {test_window[0]}~{test_window[1]}"
                f"（约 6 个月），训练截止日对齐到 StockMixer 同一天。**不是**与生产 lgbm_v3"
                f"（800 只、25 折 walk-forward、约 6 年 OOS）同等规模的比较，仅供候选间横向参考，"
                f"不能作为替换生产模型的充分证据。来源：{REPORT_PATH.name}（saved_at={report.get('saved_at')}）"
            ),
        }
        metrics = {
            "ic_mean": m["ic_mean"], "rank_ic_mean": m["rank_ic_mean"],
            "icir": m["icir"], "rank_icir": m["rank_icir"],
            "annual_return": m.get("annual_return"), "sharpe": m.get("sharpe"),
            "max_drawdown": m.get("max_drawdown"),
        }
        if args.dry_run:
            logger.info("[dry-run] 将登记 %s：RankIC=%.4f Sharpe=%.4f", model_id,
                       metrics["rank_ic_mean"], metrics.get("sharpe") or float("nan"))
            continue
        register_experimental_model(model_id, model_type=type_label, metrics=metrics,
                                    extra=extra, status="候选")

    if not args.dry_run:
        logger.info("已登记 %d 个候选模型；线上部署模型不受影响（仍由 get_active_model_id() 决定）",
                   len(CANDIDATES))


if __name__ == "__main__":
    main()
