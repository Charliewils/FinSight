"""模块一（panel）HTTP 路由：持仓、风险、Alpha、模型、市场概览桩。"""
from __future__ import annotations

import logging
import threading

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from backend import data_service, db
from backend.panel.portfolio import load_account, save_account
from backend.panel.risk.report import build_risk_report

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
def daily_picks(top_k: int = 20, model_id: str | None = None,
                force_refresh: bool = False):
    from backend.panel.predict.service import get_daily_picks
    try:
        return get_daily_picks(model_id=model_id, top_k=top_k,
                               force_refresh=force_refresh)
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


class SimulateRequest(BaseModel):
    model_id: str = "lgbm_v1"
    top_k: int = 10
    hold_days: int = 5
    rebalance: str = "weekly"


@router.post("/simulator/backtest")
def simulator_stub(req: SimulateRequest):
    return {
        "stub": True,
        "params": req.model_dump(),
        "metrics": {"annual_return": 0.182, "sharpe": 1.35, "max_drawdown": 0.146},
        "message": "回测引擎尚未实现，返回示例数据",
    }


class ChatRequest(BaseModel):
    question: str


@router.post("/ai/chat")
def ai_analyst_stub(req: ChatRequest):
    return {
        "stub": True,
        "answer": f"（示例回答）你问的是：「{req.question}」。AI 分析师模块尚未接入大模型，"
                  "后续将结合 α 变化、SHAP 解释与新闻摘要生成回答。",
    }
