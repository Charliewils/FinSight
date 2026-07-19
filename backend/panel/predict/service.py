"""预测服务：批量推理、写入 predictions 表、Daily Picks / SHAP。"""
from __future__ import annotations

import logging

import numpy as np
import pandas as pd

from backend import data_service, db
from backend.config import FEATURE_WARMUP
from backend.panel.predict.features import build_feature_panel
from backend.panel.predict.registry import get_active_model_id, load_booster, list_models
from backend.panel.predict.universe import load_constituents, load_panel

logger = logging.getLogger(__name__)


def _latest_feature_frame(panel: pd.DataFrame | None = None) -> pd.DataFrame:
    panel = panel if panel is not None else load_panel()
    dates = sorted(panel["date"].unique())
    keep_from = dates[-(FEATURE_WARMUP + 30):][0] if len(dates) > FEATURE_WARMUP + 30 else dates[0]
    panel = panel[panel["date"] >= keep_from]
    feats = build_feature_panel(panel)
    feature_cols = [c for c in feats.columns if c not in ("date", "ts_code")]
    last_date = feats["date"].max()
    day = feats[feats["date"] == last_date].copy()
    for col in feature_cols:
        mu, sigma = day[col].mean(), day[col].std(ddof=0)
        day[col] = 0.0 if not sigma else (day[col] - mu) / sigma
    return day.dropna(subset=feature_cols)


def predict_latest(model_id: str | None = None, top_k: int = 20) -> dict:
    """对最新交易日全市场打分，写库并返回 TopK。"""
    booster, feature_names, meta = load_booster(model_id)
    day = _latest_feature_frame()
    missing = [c for c in feature_names if c not in day.columns]
    if missing:
        raise RuntimeError(f"特征缺失: {missing[:5]}…")
    X = day[feature_names].values
    pred = booster.predict(X)
    day = day.copy()
    day["alpha_score"] = pred
    day["rank_pct"] = day["alpha_score"].rank(pct=True)
    # 把 CSRankNorm 预测映射为展示用「伪 5 日收益」：按分位线性缩放到约 ±3%
    day["pred_return_5d"] = day["rank_pct"].map(lambda r: (r - 0.5) * 0.06)

    as_of = str(pd.Timestamp(day["date"].iloc[0]).date())
    mid = meta["model_id"]
    rows = [
        {"date": as_of, "ts_code": r.ts_code, "model_id": mid,
         "alpha_score": float(r.alpha_score), "rank_pct": float(r.rank_pct)}
        for r in day.itertuples()
    ]
    db.init_db()
    _save_predictions(rows)

    names: dict[str, str] = {}
    try:
        info = data_service.get_stock_info(day["ts_code"].tolist())
        names.update(dict(zip(info["ts_code"], info["name"])))
    except Exception:
        pass
    try:
        cons = load_constituents().set_index("ts_code")["name"].to_dict()
        # 成分股名称优先（覆盖「代码当名称」的兜底）
        for k, v in cons.items():
            if v and v != k:
                names[k] = v
    except Exception:
        pass

    top = day.nlargest(top_k, "alpha_score")
    picks = []
    for r in top.itertuples():
        picks.append({
            "ts_code": r.ts_code,
            "name": names.get(r.ts_code, r.ts_code),
            "pred_return_5d": float(r.pred_return_5d),
            "alpha_score": float(r.alpha_score),
            "rank_pct": float(r.rank_pct),
            "confidence": float(min(0.95, 0.5 + abs(r.rank_pct - 0.5))),
        })
    return {
        "stub": False,
        "date": as_of,
        "model_id": mid,
        "backend": meta.get("backend"),
        "n_universe": int(len(day)),
        "picks": picks,
    }


def _save_predictions(rows: list[dict]) -> None:
    with db.get_conn() as conn:
        conn.executemany(
            """INSERT OR REPLACE INTO predictions
               (date, ts_code, model_id, alpha_score, rank_pct)
               VALUES (:date, :ts_code, :model_id, :alpha_score, :rank_pct)""",
            rows,
        )


def explain_top_features(ts_code: str, model_id: str | None = None,
                         top_n: int = 8) -> dict:
    """用特征对预测的局部贡献做简化解释（增益近似 / 可选 SHAP）。"""
    booster, feature_names, meta = load_booster(model_id)
    day = _latest_feature_frame()
    row = day[day["ts_code"] == ts_code]
    if row.empty:
        raise ValueError(f"当日无该股票特征: {ts_code}")
    x = row[feature_names].iloc[0]
    # 简化：用特征值 × 全局重要性近似（避免 SHAP 在无 libomp 环境下额外依赖问题）
    importance = _feature_importance(booster, feature_names)
    contrib = (x.abs() * pd.Series(importance)).sort_values(ascending=False).head(top_n)
    return {
        "ts_code": ts_code,
        "model_id": meta["model_id"],
        "features": [
            {"name": k, "value": float(x[k]), "importance": float(importance.get(k, 0)),
             "contribution": float(v)}
            for k, v in contrib.items()
        ],
    }


def _feature_importance(booster, feature_names: list[str]) -> dict[str, float]:
    if booster.backend == "lightgbm":
        imp = booster.model.feature_importance(importance_type="gain")
        total = float(imp.sum()) or 1.0
        return {n: float(v) / total for n, v in zip(feature_names, imp)}
    # sklearn HistGBM
    if hasattr(booster.model, "feature_importances_"):
        imp = booster.model.feature_importances_
        total = float(imp.sum()) or 1.0
        return {n: float(v) / total for n, v in zip(feature_names, imp)}
    return {n: 1.0 / len(feature_names) for n in feature_names}


def models_for_api() -> dict:
    models = list_models()
    return {"stub": False, "models": models, "active": get_active_model_id()}
