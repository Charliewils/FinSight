"""模块一（panel）HTTP 路由：持仓、风险、Alpha 与模型比较。"""
from __future__ import annotations

import logging
import threading

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from backend import data_service, db
from backend.panel.portfolio import load_account, save_account
from backend.panel.risk.report import build_risk_report
from backend.panel.schemas import CompareModelsRequest, LivePredictRequest

logger = logging.getLogger(__name__)

router = APIRouter(tags=["panel"])


# ---------------------------------------------------------------------------
# 持仓管理
# ---------------------------------------------------------------------------

class Holding(BaseModel):
    ts_code: str
    shares: float = Field(gt=0)
    cost_price: float = Field(gt=0)


class AccountBody(BaseModel):
    cash: float = Field(ge=0, default=0.0)
    holdings: list[Holding]


@router.get("/portfolio")
def get_portfolio():
    account = load_account()
    codes = [h["ts_code"] for h in account["holdings"]]
    info = data_service.get_stock_info(codes).set_index("ts_code")
    for h in account["holdings"]:
        h["name"] = info.loc[h["ts_code"], "name"]
        h["industry"] = info.loc[h["ts_code"], "industry"]
    return {"cash": account.get("cash", 0.0), "holdings": account["holdings"],
            "data_source": data_service.data_source_status()}


@router.put("/portfolio")
def update_portfolio(body: AccountBody):
    if not body.holdings:
        raise HTTPException(400, "持仓不能为空")
    save_account({"cash": body.cash,
                  "holdings": [h.model_dump() for h in body.holdings]})
    return {"ok": True, "n_holdings": len(body.holdings)}


# ---------------------------------------------------------------------------
# 组合风险管理
# ---------------------------------------------------------------------------

class RiskRequest(BaseModel):
    cov_method: str = "ledoit_wolf"  # sample | ewma | ledoit_wolf
    thresholds: dict | None = None


@router.post("/risk/report")
def risk_report(req: RiskRequest):
    try:
        return build_risk_report(cov_method=req.cov_method,
                                 thresholds=req.thresholds)
    except ValueError as exc:
        raise HTTPException(400, str(exc))


@router.get("/risk/metrics/history")
def risk_metric_history(metric: str = "var95_hist", limit: int = 250):
    return {"metric": metric, "history": db.load_metric_history(metric, limit)}


@router.get("/alerts/history")
def alert_history(limit: int = 100):
    return {"alerts": db.load_alert_history(limit)}


# ---------------------------------------------------------------------------
# 市场概览 / 策略模拟桩（仍属 panel 前端入口）
# ---------------------------------------------------------------------------

@router.get("/market/overview")
def market_overview_stub():
    return {
        "stub": True,
        "indices": [
            {"name": "上证指数", "value": 3245.6, "change_pct": 0.42},
            {"name": "沪深300", "value": 3890.1, "change_pct": -0.15},
            {"name": "创业板指", "value": 2101.8, "change_pct": 1.03},
        ],
        "sector_rotation": [
            {"sector": "电子", "change_pct": 2.1},
            {"sector": "白酒", "change_pct": -0.8},
            {"sector": "银行", "change_pct": 0.3},
            {"sector": "新能源", "change_pct": 1.5},
            {"sector": "医药", "change_pct": -1.2},
        ],
        "sentiment_index": 62,
    }


@router.get("/alpha/daily_picks")
def daily_picks(top_k: int = 20, model_id: str | None = None):
    from backend.panel.predict.service import predict_latest
    try:
        return predict_latest(model_id=model_id, top_k=top_k)
    except FileNotFoundError as exc:
        raise HTTPException(404, str(exc))
    except Exception as exc:
        logger.exception("每日推荐失败")
        raise HTTPException(500, str(exc))


@router.get("/alpha/explain/{ts_code}")
def alpha_explain(ts_code: str, model_id: str | None = None):
    from backend.panel.predict.service import explain_top_features
    try:
        return explain_top_features(ts_code, model_id=model_id)
    except Exception as exc:
        raise HTTPException(400, str(exc))


@router.get("/models")
def model_registry():
    from backend.panel.predict.service import models_for_api
    return models_for_api()


@router.get("/models/candidates")
def model_candidates():
    """返回当前五个可运行模型和预留的通用自研模型。"""
    from backend.panel.models.registry import list_candidate_models

    return {"models": list_candidate_models(), "ensemble": False}


class TrainRequest(BaseModel):
    max_stocks: int | None = None
    top_k: int = 30
    model_id: str | None = None


@router.post("/models/train")
def start_training(req: TrainRequest):
    """后台启动训练；用 GET /models/train/status 轮询进度。"""
    from backend.panel.predict.train import get_train_status, run_training

    st = get_train_status()
    if st.get("status") == "running":
        raise HTTPException(409, "已有训练任务在进行中")

    def _job():
        try:
            run_training(max_stocks=req.max_stocks, model_id=req.model_id,
                         top_k=req.top_k)
        except Exception:
            pass

    threading.Thread(target=_job, daemon=True).start()
    return {"ok": True, "message": "训练已启动"}


@router.get("/models/train/status")
def train_status():
    from backend.panel.predict.train import get_train_status
    return get_train_status()


@router.post("/models/compare")
def start_model_comparison(req: CompareModelsRequest):
    """后台启动公平模型比较；任务不包含回测或模型融合。"""
    from backend.panel.training.service import comparison_status, run_comparison_job

    state = comparison_status()
    if state.get("status") == "running":
        raise HTTPException(409, "已有模型比较任务在进行中")

    def _job():
        try:
            run_comparison_job(**req.model_dump())
        except Exception:
            pass

    threading.Thread(target=_job, daemon=True).start()
    return {"ok": True, "message": "模型比较已启动"}


@router.get("/models/compare/status")
def model_comparison_status():
    from backend.panel.training.service import comparison_status

    return comparison_status()


@router.get("/models/compare/rankings")
def model_comparison_rankings(
    model_name: str,
    date: str | None = None,
    top_k: int = 20,
    balanced: bool = True,
):
    """查询单个模型在某一测试日的独立股票排名。"""
    from backend.panel.training.service import get_model_rankings

    try:
        return get_model_rankings(
            model_name=model_name,
            date=date,
            top_k=top_k,
            balanced=balanced,
        )
    except FileNotFoundError as exc:
        raise HTTPException(404, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc


@router.post("/models/live-predict")
def run_saved_models_on_latest_data(req: LivePredictRequest):
    """更新最新日线并加载已有权重推理；不会触发模型训练。"""
    from backend.panel.inference.service import run_live_prediction

    try:
        return run_live_prediction(**req.model_dump())
    except FileNotFoundError as exc:
        raise HTTPException(404, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    except RuntimeError as exc:
        status_code = 409 if "正在运行" in str(exc) else 500
        raise HTTPException(status_code, str(exc)) from exc


@router.get("/models/live-predict/status")
def saved_models_latest_prediction_status():
    from backend.panel.inference.service import live_prediction_status

    return live_prediction_status()
