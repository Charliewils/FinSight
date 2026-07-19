"""IC / RankIC / ICIR 与统一 TopK 回测。"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats

from backend.config import TRADING_DAYS_PER_YEAR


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


def topk_backtest(df: pd.DataFrame, top_k: int = 30, hold_days: int = 5,
                  cost_bps: float = 10.0) -> dict:
    """等权 TopK，每 hold_days 调仓一次；成本按换手近似扣减。"""
    df = df.sort_values(["date", "pred"], ascending=[True, False])
    dates = sorted(df["date"].unique())
    rebalance_dates = dates[::hold_days]
    nav = 1.0
    curve = []
    prev_holdings = set()
    for i, d in enumerate(rebalance_dates):
        g = df[df["date"] == d].nlargest(top_k, "pred")
        holdings = set(g["ts_code"])
        # 用 fwd_ret 作为持有期收益（与标签 horizon 一致时最干净）
        period_ret = float(g["fwd_ret"].mean()) if "fwd_ret" in g else 0.0
        turnover = 1.0 if not prev_holdings else (
            len(holdings - prev_holdings) + len(prev_holdings - holdings)
        ) / max(len(holdings | prev_holdings), 1)
        cost = turnover * cost_bps / 10000
        nav *= (1 + period_ret - cost)
        curve.append({"date": d, "nav": nav, "period_ret": period_ret - cost})
        prev_holdings = holdings

    if not curve:
        return {"annual_return": 0.0, "sharpe": 0.0, "max_drawdown": 0.0, "nav_curve": []}
    s = pd.DataFrame(curve)
    rets = s["period_ret"]
    periods_per_year = TRADING_DAYS_PER_YEAR / hold_days
    ann = float((1 + rets.mean()) ** periods_per_year - 1)
    vol = float(rets.std(ddof=0) * np.sqrt(periods_per_year))
    sharpe = ann / vol if vol > 0 else 0.0
    peak = s["nav"].cummax()
    mdd = float((1 - s["nav"] / peak).max())
    return {
        "annual_return": ann,
        "sharpe": sharpe,
        "max_drawdown": mdd,
        "nav_curve": s.to_dict(orient="records"),
    }
