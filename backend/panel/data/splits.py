"""按交易日切分训练集、验证集和测试集。"""
from __future__ import annotations

from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class DateSplit:
    train_dates: tuple[pd.Timestamp, ...]
    valid_dates: tuple[pd.Timestamp, ...]
    test_dates: tuple[pd.Timestamp, ...]

    def mask(self, dates: pd.Series, part: str) -> pd.Series:
        selected = getattr(self, f"{part}_dates")
        return pd.to_datetime(dates).isin(selected)

    def as_dict(self) -> dict[str, dict[str, str | int]]:
        def describe(values: tuple[pd.Timestamp, ...]) -> dict[str, str | int]:
            return {
                "start": str(values[0].date()),
                "end": str(values[-1].date()),
                "n_dates": len(values),
            }

        return {
            "train": describe(self.train_dates),
            "valid": describe(self.valid_dates),
            "test": describe(self.test_dates),
        }


def chronological_split(
    dates,
    valid_fraction: float = 0.15,
    test_fraction: float = 0.15,
) -> DateSplit:
    """保持时间顺序切分；同一天的全部股票一定落在同一集合。"""
    unique_dates = tuple(pd.Timestamp(value) for value in sorted(pd.unique(pd.to_datetime(dates))))
    if len(unique_dates) < 10:
        raise ValueError("至少需要 10 个有效交易日才能进行时间切分")
    if not 0 < valid_fraction < 1 or not 0 < test_fraction < 1:
        raise ValueError("valid_fraction 和 test_fraction 必须位于 (0, 1)")
    n_valid = max(1, int(round(len(unique_dates) * valid_fraction)))
    n_test = max(1, int(round(len(unique_dates) * test_fraction)))
    n_train = len(unique_dates) - n_valid - n_test
    if n_train < 1:
        raise ValueError("训练日期不足，请降低验证集或测试集比例")
    return DateSplit(
        train_dates=unique_dates[:n_train],
        valid_dates=unique_dates[n_train:n_train + n_valid],
        test_dates=unique_dates[n_train + n_valid:],
    )


def walk_forward_splits(
    dates,
    train_days: int,
    valid_days: int,
    test_days: int,
    step_days: int | None = None,
) -> list[DateSplit]:
    """生成固定长度的滚动样本外窗口。"""
    values = tuple(pd.Timestamp(value) for value in sorted(pd.unique(pd.to_datetime(dates))))
    step = step_days or test_days
    if min(train_days, valid_days, test_days, step) < 1:
        raise ValueError("窗口长度必须为正整数")
    result: list[DateSplit] = []
    stop = train_days + valid_days + test_days
    for end in range(stop, len(values) + 1, step):
        start = end - stop
        result.append(DateSplit(
            train_dates=values[start:start + train_days],
            valid_dates=values[start + train_days:start + train_days + valid_days],
            test_dates=values[start + train_days + valid_days:end],
        ))
    return result

