"""模块一（panel）HTTP 路由：持仓、风险、Alpha 与模型比较。"""
from __future__ import annotations

import logging
import threading

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, field_validator, model_validator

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
    # 成本价只用于浮动盈亏展示，不参与风险计算；允许普通用户省略。
    cost_price: float | None = Field(default=None, gt=0)

    @field_validator("ts_code")
    @classmethod
    def normalize_ts_code(cls, value: str) -> str:
        """支持用户直接输入 6 位 A 股代码，也兼容标准 Tushare 代码。"""
        code = value.strip().upper()
        if code.isdigit() and len(code) == 6:
            suffix = "SH" if code.startswith(("5", "6", "9")) else "SZ"
            code = f"{code}.{suffix}"
        parts = code.split(".")
        if len(parts) != 2 or len(parts[0]) != 6 or not parts[0].isdigit() \
                or parts[1] not in {"SH", "SZ"}:
            raise ValueError("请输入 6 位 A 股代码，例如 600519 或 600519.SH")
        return code


class AccountBody(BaseModel):
    cash: float = Field(ge=0, default=0.0)
    holdings: list[Holding]

    @model_validator(mode="after")
    def validate_holdings(self):
        if not self.holdings:
            raise ValueError("请至少输入一只持仓")
        codes = [holding.ts_code for holding in self.holdings]
        if len(codes) != len(set(codes)):
            raise ValueError("存在重复股票代码，请合并股数后再分析")
        return self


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
# 市场概览 / 策略模拟
# ---------------------------------------------------------------------------

@router.get("/market/overview")
def market_overview():
    from backend.panel.market_overview import get_market_overview

    return get_market_overview()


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


@router.get("/models/benchmark/latest")
def model_benchmark_latest(include_series: bool = True):
    """返回统一 Benchmark（LGBM / XGBoost / LSTM / StockMixer）最新对照结果。"""
    from backend.panel.predict.benchmark_report import load_benchmark_latest

    return load_benchmark_latest(include_series=include_series)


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


# ---------------------------------------------------------------------------
# AI 投研助手（工具调用 Agent）
# ---------------------------------------------------------------------------

class ChatMessage(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    history: list[ChatMessage] | None = None
    page_context: dict | None = None
    # chat=deepseek-chat（快） / reasoner=deepseek-reasoner（慢、更强推理）
    llm_profile: str | None = Field(default=None, description="chat | reasoner")


@router.post("/ai/chat")
def ai_chat(req: ChatRequest):
    """终端小猫：先工具后回答；可带页面上下文与结构化卡片。"""
    from backend.panel.agent import chat as agent_chat

    history = [m.model_dump() for m in (req.history or [])]
    try:
        return agent_chat(
            req.question,
            history=history,
            page_context=req.page_context,
            llm_profile=req.llm_profile,
        )
    except Exception as exc:
        logger.exception("AI chat failed")
        raise HTTPException(500, str(exc)) from exc


@router.post("/ai/chat/stream")
def ai_chat_stream(req: ChatRequest):
    """SSE 流：thinking / tool_start / tool_done / token / done。"""
    import json as _json

    from fastapi.responses import StreamingResponse

    from backend.panel.agent.service import chat_events

    history = [m.model_dump() for m in (req.history or [])]

    def _gen():
        try:
            for event in chat_events(
                req.question,
                history=history,
                page_context=req.page_context,
                llm_profile=req.llm_profile,
            ):
                yield f"data: {_json.dumps(event, ensure_ascii=False)}\n\n"
        except Exception as exc:
            logger.exception("AI chat stream failed")
            yield f"data: {_json.dumps({'event': 'error', 'error': str(exc)}, ensure_ascii=False)}\n\n"

    return StreamingResponse(_gen(), media_type="text/event-stream")
