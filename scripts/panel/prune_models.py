"""清理模型注册表：每个"模型家族"只保留一个最优版本，其余候选/历史版本连同权重文件一并删除。

实际清理逻辑在 `backend/panel/predict/registry.py::prune_family()`（同一份逻辑也会在
`set_deployed()` / `save_model()` / `save_stockmixer_model()` 把某个模型切换为
"已部署"时自动触发一次，所以正常流程下不需要手动跑这个脚本）。这里主要用于：
- 清理历史遗留下来的多版本模型（比如本次上线 StockMixer 前遗留的 lgbm_v1~v3）；
- `--dry-run` 排查"当前每个家族到底会保留哪个版本"。

模型家族划分规则：
- LightGBM 与 HistGBM（后者是缺 libomp 时的自动回退）统一算作 "lgbm" 家族。
- 其余模型按 `backend` 字段分组（如 "stockmixer"）。

只处理 `servable != False` 的模型。带 `servable=False` 的实验性对照模型
（如 xgboost_aligned_v1 / lstm_aligned_v1）本身就无法上线，是留作横向对比的历史
基准记录，不属于"上线模型"范畴，本脚本不会动它们。

用法:
  .venv/bin/python scripts/panel/prune_models.py --dry-run       # 先看会删什么，不实际执行
  .venv/bin/python scripts/panel/prune_models.py                 # 清理所有家族
  .venv/bin/python scripts/panel/prune_models.py --family lgbm   # 只清理 lgbm 家族
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from backend.panel.predict.registry import _family_key, list_models, prune_family

METRIC_CHOICES = ["rank_ic", "ic", "icir", "sharpe", "annual_return"]


def main() -> None:
    parser = argparse.ArgumentParser(description="每个模型家族只保留一个最优版本")
    parser.add_argument("--metric", default="rank_ic", choices=METRIC_CHOICES)
    parser.add_argument("--family", default=None, help="只清理指定家族（如 lgbm / stockmixer），留空则清理全部家族")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    servable = [m for m in list_models() if m.get("servable") is not False]
    families = sorted({_family_key(m) for m in servable})
    if args.family:
        families = [f for f in families if f == args.family]

    if args.dry_run:
        for fam in families:
            members = [m for m in servable if _family_key(m) == fam]
            if len(members) <= 1:
                continue

            def sort_key(m: dict):
                deployed = 1 if m.get("status") == "已部署" else 0
                val = m.get(args.metric)
                val = val if isinstance(val, (int, float)) else float("-inf")
                return (deployed, val, m.get("trained_at") or "")

            ranked = sorted(members, key=sort_key, reverse=True)
            keep, drop = ranked[0], ranked[1:]
            print(f"[{fam}] 保留 {keep['model_id']}（{args.metric}={keep.get(args.metric)}, status={keep.get('status')}）")
            for m in drop:
                print(f"[{fam}] 会删除 {m['model_id']}（{args.metric}={m.get(args.metric)}, status={m.get('status')}）")
        print("\n（--dry-run，未实际执行）")
        return

    total_dropped: list[str] = []
    for fam in families:
        dropped = prune_family(fam, metric=args.metric)
        total_dropped.extend(dropped)
    if not total_dropped:
        print("没有需要清理的重复模型。")
        return
    print(f"已清理 {len(total_dropped)} 个模型: {total_dropped}")


if __name__ == "__main__":
    main()
