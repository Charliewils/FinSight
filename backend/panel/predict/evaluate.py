"""旧 LightGBM 路线使用的 IC / RankIC / ICIR 兼容函数。"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats

def daily_ic(pred: pd.Series, label: pd.Series, method: str = "pearson") -> float:
    if len(pred) < 5 or pred.nunique() < 2 or label.nunique() < 2:
        return np.nan
    if method == "spearman":
        return float(stats.spearmanr(pred, label).correlation)
    return float(stats.pearsonr(pred, label)[0])


def calc_ic_series(df: pd.DataFrame, pred_col: str = "pred",
                   label_col: str = "fwd_ret") -> pd.DataFrame:
    rows = []
    for dt, g in df.groupby("date"):
        ic = daily_ic(g[pred_col], g[label_col], "pearson")
        ric = daily_ic(g[pred_col], g[label_col], "spearman")
        rows.append({"date": dt, "ic": ic, "rank_ic": ric})
    return pd.DataFrame(rows).dropna()


def summarize_ic(ic_df: pd.DataFrame) -> dict:
    if ic_df.empty:
        return {"ic_mean": 0.0, "rank_ic_mean": 0.0, "icir": 0.0, "rank_icir": 0.0, "n_days": 0}
    ic_mean = float(ic_df["ic"].mean())
    ric_mean = float(ic_df["rank_ic"].mean())
    ic_std = float(ic_df["ic"].std(ddof=0)) or 1e-9
    ric_std = float(ic_df["rank_ic"].std(ddof=0)) or 1e-9
    return {
        "ic_mean": ic_mean,
        "rank_ic_mean": ric_mean,
        "icir": ic_mean / ic_std,
        "rank_icir": ric_mean / ric_std,
        "n_days": int(len(ic_df)),
    }
