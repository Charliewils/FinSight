"""模型注册表：元数据 JSON + joblib 权重文件。"""
from __future__ import annotations

import json
import logging
from datetime import datetime
from pathlib import Path

import joblib

from backend.config import MODEL_DIR

logger = logging.getLogger(__name__)
REGISTRY_FILE = MODEL_DIR / "registry.json"


def _load_registry() -> dict:
    if REGISTRY_FILE.exists():
        return json.loads(REGISTRY_FILE.read_text())
    return {"models": []}


def _save_registry(reg: dict) -> None:
    REGISTRY_FILE.write_text(json.dumps(reg, ensure_ascii=False, indent=2))


def list_models() -> list[dict]:
    return _load_registry().get("models", [])


def get_model_meta(model_id: str) -> dict | None:
    for m in list_models():
        if m["model_id"] == model_id:
            return m
    return None


def get_active_model_id() -> str | None:
    models = list_models()
    deployed = [m for m in models if m.get("status") == "已部署"]
    if deployed:
        return deployed[-1]["model_id"]
    return models[-1]["model_id"] if models else None


def save_model(model_id: str, booster, feature_names: list[str],
               metrics: dict, extra: dict | None = None) -> dict:
    path = MODEL_DIR / f"{model_id}.joblib"
    joblib.dump({"booster": booster, "feature_names": feature_names}, path)
    meta = {
        "model_id": model_id,
        "type": "LightGBM" if booster.backend == "lightgbm" else "HistGBM",
        "backend": booster.backend,
        "path": str(path),
        "trained_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "status": "已部署",
        "ic": metrics.get("ic_mean"),
        "rank_ic": metrics.get("rank_ic_mean"),
        "icir": metrics.get("icir"),
        "rank_icir": metrics.get("rank_icir"),
        "annual_return": metrics.get("annual_return"),
        "sharpe": metrics.get("sharpe"),
        "max_drawdown": metrics.get("max_drawdown"),
        "n_features": len(feature_names),
        **(extra or {}),
    }
    reg = _load_registry()
    # 同 id 覆盖；其余降级为历史
    models = [m for m in reg["models"] if m["model_id"] != model_id]
    for m in models:
        if m.get("status") == "已部署":
            m["status"] = "历史"
    models.append(meta)
    reg["models"] = models
    _save_registry(reg)
    logger.info("模型已注册: %s IC=%.4f RankIC=%.4f", model_id,
                meta.get("ic") or 0, meta.get("rank_ic") or 0)
    return meta


def load_booster(model_id: str | None = None):
    model_id = model_id or get_active_model_id()
    if not model_id:
        raise FileNotFoundError("尚无已训练模型，请先运行 scripts/panel/train_lgbm.py")
    meta = get_model_meta(model_id)
    if meta is None:
        raise FileNotFoundError(f"未知模型: {model_id}")
    blob = joblib.load(Path(meta["path"]))
    return blob["booster"], blob["feature_names"], meta
