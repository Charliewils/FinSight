"""Agent 只读工具：封装系统已有能力，统一返回结构。"""
from __future__ import annotations

import logging
from datetime import datetime
from typing import Any, Callable

from backend.panel.agent.glossary import list_terms, lookup_term
from backend.panel.agent.news import search_stock_news

logger = logging.getLogger(__name__)


def _ok(data: Any, *, source: str, as_of: str | None = None, **extra) -> dict:
    out = {
        "status": "success",
        "data": data,
        "as_of": as_of or datetime.now().strftime("%Y-%m-%d"),
        "source": source,
    }
    out.update(extra)
    return out


def _err(message: str, *, source: str) -> dict:
    return {
        "status": "error",
        "error": message,
        "data": None,
        "as_of": datetime.now().strftime("%Y-%m-%d"),
        "source": source,
    }


def tool_get_daily_picks(top_k: int = 5, model_id: str | None = None) -> dict:
    from backend.panel.predict.service import get_daily_picks

    try:
        data = get_daily_picks(model_id=model_id, top_k=int(top_k))
        picks = data.get("picks") or []
        slim = [
            {
                "rank": i + 1,
                "ts_code": p.get("ts_code"),
                "name": p.get("name"),
                "alpha_score": p.get("alpha_score"),
                "pred_return_5d": p.get("pred_return_5d"),
                "confidence": p.get("confidence"),
            }
            for i, p in enumerate(picks)
        ]
        return _ok(
            {
                "date": data.get("date"),
                "model_id": data.get("model_id"),
                "backend": data.get("backend"),
                "n_universe": data.get("n_universe"),
                "picks": slim,
                "disclaimer": "pred_return_5d 为本系统展示用分位映射，非真实收益承诺。",
            },
            source="FinSight Alpha",
            as_of=str(data.get("date") or ""),
        )
    except Exception as exc:
        logger.exception("get_daily_picks failed")
        return _err(str(exc), source="FinSight Alpha")


def tool_explain_prediction(ts_code: str, model_id: str | None = None) -> dict:
    from backend.panel.predict.service import explain_top_features, get_daily_picks

    code = (ts_code or "").strip().upper()
    if code.isdigit() and len(code) == 6:
        suffix = "SH" if code.startswith(("5", "6", "9")) else "SZ"
        code = f"{code}.{suffix}"
    try:
        explain = explain_top_features(code, model_id=model_id)
        # 附带当日排名（若在池内）
        rank_info = None
        try:
            picks = get_daily_picks(model_id=model_id, top_k=800)
            for i, p in enumerate(picks.get("picks") or [], start=1):
                if p.get("ts_code") == code:
                    rank_info = {
                        "rank": i,
                        "ts_code": code,
                        "name": p.get("name"),
                        "alpha_score": p.get("alpha_score"),
                        "pred_return_5d": p.get("pred_return_5d"),
                        "confidence": p.get("confidence"),
                        "date": picks.get("date"),
                    }
                    break
        except Exception:
            pass
        return _ok(
            {"explain": explain, "rank": rank_info},
            source="FinSight Alpha Explain",
            as_of=(rank_info or {}).get("date"),
        )
    except Exception as exc:
        return _err(str(exc), source="FinSight Alpha Explain")


def tool_compare_models() -> dict:
    try:
        from backend.panel.predict.benchmark_report import load_benchmark_latest

        data = load_benchmark_latest(include_series=False)
        return _ok(data, source="FinSight Model Arena", as_of=str(data.get("as_of") or data.get("date") or ""))
    except Exception as exc:
        try:
            from backend.panel.predict.service import models_for_api

            return _ok(models_for_api(), source="FinSight Model Registry")
        except Exception as exc2:
            return _err(f"{exc}; {exc2}", source="FinSight Model Arena")


def tool_get_portfolio() -> dict:
    from backend import data_service
    from backend.panel.portfolio import load_account

    try:
        account = load_account()
        codes = [h["ts_code"] for h in account.get("holdings") or []]
        info = data_service.get_stock_info(codes).set_index("ts_code") if codes else None
        holdings = []
        for h in account.get("holdings") or []:
            code = h["ts_code"]
            holdings.append({
                "ts_code": code,
                "shares": h.get("shares"),
                "cost_price": h.get("cost_price"),
                "name": None if info is None else str(info.loc[code, "name"]) if code in info.index else code,
                "industry": None if info is None else str(info.loc[code, "industry"]) if code in info.index else None,
            })
        return _ok(
            {"cash": account.get("cash", 0.0), "holdings": holdings, "n_holdings": len(holdings)},
            source="FinSight Portfolio",
        )
    except Exception as exc:
        return _err(str(exc), source="FinSight Portfolio")


def tool_analyze_portfolio_risk() -> dict:
    from backend.panel.risk.report import build_risk_report

    try:
        report = build_risk_report(persist=False)
        account = report.get("account") or {}
        nav = float(account.get("nav") or 0) or 1.0
        stock_value = float(account.get("stock_value") or 0)
        primary = report.get("primary_risk_estimate") or {}
        summary = {
            "as_of": report.get("as_of"),
            "nav": account.get("nav"),
            "cash": account.get("cash"),
            "stock_exposure": stock_value / nav,
            "annualized_volatility": (report.get("summary") or {}).get("annualized_volatility"),
            "max_drawdown": (report.get("summary") or {}).get("max_drawdown"),
            "var95": (primary.get("95") or {}).get("var"),
            "cvar95": (primary.get("95") or {}).get("cvar"),
            "assessment": report.get("risk_assessment"),
            "alerts": report.get("alerts") or [],
            "top_risk_contributors": sorted(
                [
                    {
                        "ts_code": h.get("ts_code"),
                        "name": h.get("name"),
                        "account_weight": h.get("account_weight"),
                        "shapley_share": h.get("shapley_share"),
                    }
                    for h in (report.get("holdings") or [])
                ],
                key=lambda x: float(x.get("shapley_share") or 0),
                reverse=True,
            )[:5],
        }
        return _ok(summary, source="FinSight Risk", as_of=str(report.get("as_of") or ""))
    except Exception as exc:
        return _err(str(exc), source="FinSight Risk")


def tool_get_market_summary() -> dict:
    try:
        from backend.panel.market_overview import get_market_overview

        data = get_market_overview()
        slim = {
            "as_of": data.get("as_of") or data.get("updated_at"),
            "market_status": data.get("market_status"),
            "indices": data.get("indices"),
            "breadth": data.get("breadth"),
            "sentiment_index": data.get("sentiment_index"),
            "leading_sectors": (data.get("sector_rotation") or [])[:5],
            "news_headlines": [
                {
                    "title": n.get("title"),
                    "published_at": n.get("published_at"),
                    "source": n.get("source"),
                    "url": n.get("url"),
                }
                for n in (data.get("news") or [])[:5]
            ],
        }
        return _ok(slim, source="FinSight Market", as_of=str(slim.get("as_of") or ""))
    except Exception as exc:
        return _err(str(exc), source="FinSight Market")


def tool_explain_term(term: str) -> dict:
    hit = lookup_term(term)
    if not hit:
        return _err(
            f"未找到术语「{term}」。可用术语：{', '.join(list_terms()[:12])}…",
            source="FinSight Glossary",
        )
    return _ok(hit, source="FinSight Glossary")


def tool_search_stock_news(
    symbol: str | None = None,
    company_name: str | None = None,
    days: int = 7,
) -> dict:
    result = search_stock_news(symbol=symbol, company_name=company_name, days=days)
    if result.get("status") == "error" and not result.get("items"):
        return _err(result.get("error") or "新闻搜索失败", source="Eastmoney")
    return _ok(
        result,
        source="Eastmoney",
        as_of=result.get("as_of"),
    )


TOOL_SPECS: list[dict[str, Any]] = [
    {
        "name": "get_daily_picks",
        "description": "查询今日 Alpha 推荐榜（默认 Top5）。",
        "parameters": {"top_k": "int, optional", "model_id": "str, optional"},
    },
    {
        "name": "explain_prediction",
        "description": "解释某只股票为何获得当前分数/排名。",
        "parameters": {"ts_code": "str", "model_id": "str, optional"},
    },
    {
        "name": "compare_models",
        "description": "查看模型对比/Arena 最新指标。",
        "parameters": {},
    },
    {
        "name": "get_portfolio",
        "description": "查询当前演示持仓。",
        "parameters": {},
    },
    {
        "name": "analyze_portfolio_risk",
        "description": "分析当前组合风险（VaR/回撤/风险贡献等）。",
        "parameters": {},
    },
    {
        "name": "get_market_summary",
        "description": "获取市场概览摘要。",
        "parameters": {},
    },
    {
        "name": "explain_term",
        "description": "用大白话解释投资/系统术语（IC、VaR、pred_return_5d 等）。",
        "parameters": {"term": "str"},
    },
    {
        "name": "search_stock_news",
        "description": "搜索近 N 天股票新闻/公告。symbol 或 company_name 二选一即可。",
        "parameters": {
            "symbol": "str, optional",
            "company_name": "str, optional",
            "days": "int, default 7",
        },
    },
]


TOOL_IMPL: dict[str, Callable[..., dict]] = {
    "get_daily_picks": tool_get_daily_picks,
    "explain_prediction": tool_explain_prediction,
    "compare_models": tool_compare_models,
    "get_portfolio": tool_get_portfolio,
    "analyze_portfolio_risk": tool_analyze_portfolio_risk,
    "get_market_summary": tool_get_market_summary,
    "explain_term": tool_explain_term,
    "search_stock_news": tool_search_stock_news,
}


def run_tool(name: str, arguments: dict | None = None) -> dict:
    fn = TOOL_IMPL.get(name)
    if not fn:
        return _err(f"未知工具: {name}", source="agent")
    args = arguments or {}
    try:
        return fn(**args)
    except TypeError as exc:
        return _err(f"参数错误: {exc}", source=name)
    except Exception as exc:
        logger.exception("tool %s failed", name)
        return _err(str(exc), source=name)
