"""在同一评估口径的候选模型里，按指标选最优的一个设为线上「已部署」模型。

不训练、不改权重，只是在已经注册过的候选模型之间切换 registry.json 里的
`status`——用于「上线的模型应该是各自指标最好的那个」这类场景：不同时间点、
不同超参跑出来的多个候选（比如 StockMixer 单 seed vs 5-seed 集成），选指标
最好的那个正式上线。

安全限制（刻意，不提供 `--force` 绕过入口以外的快捷方式）：
  1) 拒绝 `servable=False` 的实验性模型（只登记了指标，没有可加载的权重文件，
     选中它会导致线上推理直接报错）——见 `registry.set_deployed()`。
  2) 默认要求候选之间的评估口径（`test_window`）一致，否则直接比较指标数值
     没有意义（比如 800 只股票 25 折 walk-forward 的 IC，和 276 只股票单一
     6 个月测试窗口的 IC，不是一个东西）。没有 `test_window` 字段的候选
     （常见于旧的滚动 CV 训练产物）会被跳过一致性检查但仍参与排名，用
     `--force` 可以跳过这层检查（自己确认过口径可比时用）。

用法:
  # 列出所有可上线（servable!=False）模型的指标排名，不做任何改动
  .venv/bin/python scripts/panel/promote_best_model.py --dry-run

  # 在显式给定的候选集合里选 RankIC 最高的部署（推荐：自己先想清楚"哪些候选可比"）
  .venv/bin/python scripts/panel/promote_best_model.py --candidates stockmixer_v1,stockmixer_5seed_ensemble_v1

  # 换个指标（sharpe / ic / icir / annual_return）
  .venv/bin/python scripts/panel/promote_best_model.py --candidates stockmixer_v1,stockmixer_5seed_ensemble_v1 --metric sharpe
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from backend.panel.predict.registry import list_models, set_deployed

METRICS = ("rank_ic", "ic", "icir", "sharpe", "annual_return")


def main():
    p = argparse.ArgumentParser(description="在同一评估口径的候选模型里选指标最优的上线")
    p.add_argument("--candidates", default=None,
                  help="逗号分隔的候选 model_id；留空 = 所有 servable!=False 的模型都参与排名"
                       "（但强烈建议显式指定，避免把评估口径完全不同的模型硬比）")
    p.add_argument("--metric", default="rank_ic", choices=METRICS)
    p.add_argument("--force", action="store_true", help="跳过 test_window 一致性检查")
    p.add_argument("--dry-run", action="store_true", help="只打印排名，不执行部署")
    args = p.parse_args()

    models = list_models()
    servable = [m for m in models if m.get("servable") is not False]
    if args.candidates:
        ids = [c.strip() for c in args.candidates.split(",") if c.strip()]
        pool = [m for m in servable if m["model_id"] in ids]
        missing = set(ids) - {m["model_id"] for m in pool}
        if missing:
            raise SystemExit(f"以下 model_id 不存在或不可上线（servable=False）: {missing}")
    else:
        pool = servable
    if not pool:
        raise SystemExit("没有可比较/可上线的候选模型")

    windows = {tuple(m["test_window"]) for m in pool if m.get("test_window")}
    if len(windows) > 1 and not args.force:
        raise SystemExit(
            f"候选模型的评估口径（test_window）不一致：{windows}，直接比较 {args.metric} 数值没有意义。\n"
            f"请用 --candidates 缩小到同一口径的模型，或确认可比后加 --force 跳过此检查。"
        )

    def score(m: dict) -> float:
        v = m.get(args.metric)
        return v if v is not None else float("-inf")

    ranked = sorted(pool, key=score, reverse=True)
    print(f"候选排名（按 {args.metric} 降序）：")
    for m in ranked:
        v = m.get(args.metric)
        v_str = f"{v:.4f}" if isinstance(v, (int, float)) else "N/A"
        window = m.get("test_window")
        window_str = f"test={window[0]}~{window[1]}" if window else "test_window=?"
        print(f"  {m['model_id']:<32} {args.metric}={v_str:<10} status={m.get('status', '?'):<4} "
             f"backend={m.get('backend', '?'):<12} {window_str}")

    best = ranked[0]
    if score(best) == float("-inf"):
        raise SystemExit(f"所有候选都没有 {args.metric} 数值，无法选优")
    print(f"\n最优候选: {best['model_id']}（{args.metric}={best.get(args.metric):.4f}）")

    if args.dry_run:
        print("（--dry-run，未执行部署）")
        return
    if best["model_id"] == next((m["model_id"] for m in models if m.get("status") == "已部署"), None):
        print("该模型已经是线上激活模型，无需切换。")
        return
    meta = set_deployed(best["model_id"])
    print(f"✅ 已切换线上激活模型: {meta['model_id']}（status={meta['status']}）")


if __name__ == "__main__":
    main()
