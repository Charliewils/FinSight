"""标签构造与训练面板：前瞻收益 + 横截面 CSRankNorm。"""
from __future__ import annotations

import numpy as np
import pandas as pd

from backend.config import FEATURE_WARMUP, PREDICT_HORIZON
from backend.panel.predict.features import build_feature_panel


def cs_rank_norm(s: pd.Series) -> pd.Series:
    """横截面百分位秩映射到 [-1, 1]（近似均匀）。"""
    r = s.rank(pct=True, method="average")
    return (r - 0.5) * 2


def cs_zscore(s: pd.Series) -> pd.Series:
    mu, sigma = s.mean(), s.std(ddof=0)
    if sigma == 0 or np.isnan(sigma):
        return s * 0.0
    return (s - mu) / sigma


def make_labels(panel: pd.DataFrame, horizon: int = PREDICT_HORIZON) -> pd.DataFrame:
    """前瞻 horizon 日收益，并做逐日横截面 rank 归一化。"""
    d = panel.sort_values(["ts_code", "date"]).copy()
    d["fwd_ret"] = d.groupby("ts_code")["close"].transform(
        lambda x: x.shift(-horizon) / x - 1)
    d["label"] = d.groupby("date")["fwd_ret"].transform(cs_rank_norm)
    return d[["date", "ts_code", "fwd_ret", "label"]]


def build_train_frame(panel: pd.DataFrame,
                      horizon: int = PREDICT_HORIZON) -> pd.DataFrame:
    """特征 + 标签合并，特征做横截面 z-score，丢掉预热与标签缺失行。"""
    feats = build_feature_panel(panel)
    labels = make_labels(panel, horizon=horizon)
    df = feats.merge(labels, on=["date", "ts_code"], how="inner")

    feature_cols = [c for c in df.columns
                    if c not in ("date", "ts_code", "fwd_ret", "label")]
    # 横截面标准化特征（按日）
    for col in feature_cols:
        df[col] = df.groupby("date")[col].transform(cs_zscore)

    # 丢掉特征预热期与末尾无标签期
    dates = sorted(df["date"].unique())
    if len(dates) <= FEATURE_WARMUP + horizon:
        raise ValueError("样本交易日不足，请扩大股票池或拉更长历史")
    valid_dates = set(dates[FEATURE_WARMUP: -horizon] if horizon > 0 else dates[FEATURE_WARMUP:])
    df = df[df["date"].isin(valid_dates)].dropna(subset=["label"] + feature_cols)
    df.attrs["feature_cols"] = feature_cols
    return df.reset_index(drop=True)


def rolling_splits(dates: list, train_years: int = 2, valid_months: int = 3,
                   step_months: int = 3) -> list[tuple[pd.Timestamp, pd.Timestamp, pd.Timestamp, pd.Timestamp]]:
    """生成滚动窗口 (train_start, train_end, valid_start, valid_end)。"""
    dates = pd.to_datetime(sorted(dates))
    if len(dates) == 0:
        return []
    train_delta = pd.DateOffset(years=train_years)
    valid_delta = pd.DateOffset(months=valid_months)
    step_delta = pd.DateOffset(months=step_months)

    splits = []
    cursor = dates[0] + train_delta
    end = dates[-1]
    while cursor + valid_delta <= end:
        train_start = cursor - train_delta
        train_end = cursor - pd.Timedelta(days=1)
        valid_start = cursor
        valid_end = cursor + valid_delta - pd.Timedelta(days=1)
        # 对齐到实际交易日范围
        if train_start <= dates[0]:
            train_start = dates[0]
        splits.append((train_start, train_end, valid_start, valid_end))
        cursor = cursor + step_delta
    return splits
