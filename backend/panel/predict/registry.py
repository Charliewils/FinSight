"""模型注册表：元数据 JSON + joblib 权重文件。"""
from __future__ import annotations

import json
import logging
from datetime import datetime
from pathlib import Path

import joblib

from backend.config import MODEL_DIR
from backend.panel.predict.booster import _ensure_libomp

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
               metrics: dict, extra: dict | None = None,
               status: str = "已部署") -> dict:
    """注册模型到 registry。

    Args:
        status: 默认"已部署"（生产训练流程 `train.py::run_training` 的行为不变：
            新模型自动成为线上激活模型，其余"已部署"模型自动降级为"历史"）。
            传 `status="候选"` 可以注册一个仅供对比评估、**不影响线上激活模型**
            的版本（例如训练数据/股票池对齐实验用的候选模型）——这种情况下不会
            触碰其他模型的 status，`get_active_model_id()` 也不会选中它。
    """
    path = MODEL_DIR / f"{model_id}.joblib"
    joblib.dump({"booster": booster, "feature_names": feature_names}, path)
    meta = {
        "model_id": model_id,
        "type": "LightGBM" if booster.backend == "lightgbm" else "HistGBM",
        "backend": booster.backend,
        "path": str(path),
        "trained_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "status": status,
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
    # 同 id 覆盖；只有新模型本身是"已部署"时，才把其余"已部署"模型降级为历史
    models = [m for m in reg["models"] if m["model_id"] != model_id]
    if status == "已部署":
        for m in models:
            if m.get("status") == "已部署":
                m["status"] = "历史"
    models.append(meta)
    reg["models"] = models
    _save_registry(reg)
    logger.info("模型已注册: %s（status=%s）IC=%.4f RankIC=%.4f", model_id, status,
                meta.get("ic") or 0, meta.get("rank_ic") or 0)
    return meta


def load_booster(model_id: str | None = None):
    model_id = model_id or get_active_model_id()
    if not model_id:
        raise FileNotFoundError("尚无已训练模型，请先运行 scripts/panel/train_lgbm.py")
    meta = get_model_meta(model_id)
    if meta is None:
        raise FileNotFoundError(f"未知模型: {model_id}")
    if meta.get("servable") is False:
        # 实验性模型（XGBoost / LSTM / StockMixer 等）：只登记指标供「模型实验室」
        # 页面对比展示，没有走 save_model() 落盘 joblib，也没有接入线上推理链路
        # （权重格式不同、特征管线不同）。真调用到这里说明有人手动传了这个 model_id
        # 去做在线推理——直接给出清晰报错，而不是让 joblib.load 因为找不到文件/
        # 反序列化失败报出一个让人摸不着头脑的异常。
        raise ValueError(
            f"模型 {model_id} 是实验性模型（{meta.get('type', '?')}"
            f"），暂未接入线上推理链路，仅供在模型实验室对比查看，不能用于 /alpha 推荐。"
        )
    # 反序列化 LightGBM Booster 前必须先注入 libomp 路径，
    # 否则在未曾调用过 get_backend() 的进程（如独立推理进程）里会 dlopen 失败。
    _ensure_libomp()
    blob = joblib.load(Path(meta["path"]))
    return blob["booster"], blob["feature_names"], meta


def register_experimental_model(model_id: str, *, model_type: str, metrics: dict,
                                extra: dict | None = None, status: str = "候选") -> dict:
    """登记一个「不走生产 joblib 序列化」的实验性模型（XGBoost / LSTM / StockMixer 等），
    只为了让它出现在「模型实验室」页面里和 lgbm 系模型一起对比查看，不落盘 booster、
    不接入 `load_booster` 的在线推理路径（`servable=False`，误调用会给出明确报错，
    见上面 `load_booster` 的检查）。

    和 `save_model()` 的区别：`save_model()` 要求传入一个真正的 booster 对象（要能
    `joblib.dump`、要有 `.backend` 属性），这里只登记指标 + 元信息，`path` 指向实验
    报告/权重文件的位置供人工查阅，不代表可以从这个路径反序列化出可预测的模型。
    """
    meta = {
        "model_id": model_id,
        "type": model_type,
        "backend": model_type.lower(),
        "servable": False,
        "trained_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "status": status,
        "ic": metrics.get("ic_mean") if metrics.get("ic_mean") is not None else metrics.get("ic"),
        "rank_ic": metrics.get("rank_ic_mean") if metrics.get("rank_ic_mean") is not None else metrics.get("rank_ic"),
        "icir": metrics.get("icir"),
        "rank_icir": metrics.get("rank_icir"),
        "annual_return": metrics.get("annual_return"),
        "sharpe": metrics.get("sharpe"),
        "max_drawdown": metrics.get("max_drawdown"),
        **(extra or {}),
    }
    reg = _load_registry()
    models = [m for m in reg["models"] if m["model_id"] != model_id]
    if status == "已部署":
        for m in models:
            if m.get("status") == "已部署":
                m["status"] = "历史"
    models.append(meta)
    reg["models"] = models
    _save_registry(reg)
    logger.info("实验性模型已登记（不可在线推理，仅供对比）: %s（status=%s）RankIC=%.4f",
               model_id, status, meta.get("rank_ic") or 0)
    return meta
