"""投研 Agent：先工具后回答；支持页面上下文、结构化卡片、可选 LLM。"""
from __future__ import annotations

import json
import logging
import os
import re
from typing import Any, Iterator

from backend.panel.agent.glossary import TERMS, lookup_term
from backend.panel.agent.llm_config import (
    build_chat_payload,
    llm_api_key,
    llm_base_url,
    llm_enabled,
    llm_timeout_seconds,
    resolve_llm_model,
)
from backend.panel.agent.tools import TOOL_SPECS, run_tool

logger = logging.getLogger(__name__)

_DISCLAIMER = "仅供研究参考，不构成投资建议。"
_CODE_RE = re.compile(r"(?<!\d)([0-9]{6})(?:\.(?:SH|SZ))?(?!\d)", re.I)
_CAT_ZH = {
    "company_announcement": "公司公告",
    "media_report": "媒体报道",
    "market_rumor": "市场传闻",
}


def _extract_codes(text: str) -> list[str]:
    return list(dict.fromkeys(m.group(1) for m in _CODE_RE.finditer(text or "")))


def _match_glossary(question: str) -> str | None:
    q = question or ""
    ql = q.lower()
    candidates: list[tuple[int, str]] = []
    for key, meta in TERMS.items():
        names = [key, *(meta.get("aliases") or [])]
        for name in names:
            n = str(name)
            if n.lower() in ql or n in q:
                candidates.append((len(n), key))
    if candidates:
        candidates.sort(key=lambda x: x[0], reverse=True)
        return candidates[0][1]
    m = re.search(r"(?:什么是|啥是|解释一下|解释下)\s*([A-Za-z\u4e00-\u9fff0-9_]+)", q)
    if m:
        hit = lookup_term(m.group(1))
        return hit["term"] if hit else m.group(1)
    return None


def _extract_company_guess(text: str) -> str | None:
    t = (text or "").strip()
    patterns = [
        r"([\u4e00-\u9fffA-Za-z]{2,12}?)(?:的)?(?:最近|近期)?有(?:什么|何)?(?:新闻|公告|消息)",
        r"(?:关于|看看|查询)([\u4e00-\u9fffA-Za-z]{2,12}?)(?:的)?(?:新闻|公告|消息)",
        r"([\u4e00-\u9fffA-Za-z]{2,12}?)(?:的)?(?:新闻|公告|消息)",
    ]
    stop = {"今天", "今日", "这个", "股票", "公司", "一下", "什么", "最近", "近期", "有什么", "哪些"}
    for p in patterns:
        m = re.search(p, t)
        if m:
            name = m.group(1).strip()
            name = re.sub(r"(有什么|什么|最近|近期)$", "", name)
            if name and name not in stop and not name.isdigit():
                return name
    return None


def _focus_from_context(page_context: dict | None) -> str | None:
    ctx = page_context or {}
    focus = ctx.get("focus_symbol") or ctx.get("focus_ts_code")
    if focus:
        return str(focus)
    picks = ctx.get("top_picks") or []
    if picks and isinstance(picks[0], dict) and picks[0].get("ts_code"):
        return str(picks[0]["ts_code"])
    holdings = ctx.get("holdings") or []
    if holdings and isinstance(holdings[0], dict) and holdings[0].get("ts_code"):
        return str(holdings[0]["ts_code"])
    return None


def plan_tools(question: str, page_context: dict | None = None) -> list[tuple[str, dict]]:
    """确定性工具规划（最多 3 个），可感知当前页上下文。"""
    q = (question or "").strip()
    ql = q.lower()
    ctx = page_context or {}
    calls: list[tuple[str, dict]] = []
    model_id = ctx.get("model_id")

    term = _match_glossary(q)
    if term and any(k in q for k in ("什么", "啥", "解释", "意思", "白话", "术语")):
        calls.append(("explain_term", {"term": term}))

    codes = _extract_codes(q)
    # 指代：「这只为什么上榜」→ 用当前页焦点/Top1
    deixis = any(k in q for k in ("这只", "这支", "该股", "上榜", "为什么推荐", "为啥推荐", "为啥上榜", "为什么上榜"))
    if not codes and deixis:
        focus = _focus_from_context(ctx)
        if focus:
            extracted = _extract_codes(str(focus))
            codes = extracted or [str(focus).split(".")[0]]

    wants_news = any(k in q for k in ("新闻", "公告", "消息", "舆情", "报道"))
    if wants_news:
        if codes:
            calls.append(("search_stock_news", {"symbol": codes[0], "days": 7}))
        else:
            company = _extract_company_guess(q)
            if company:
                calls.append(("search_stock_news", {"company_name": company, "days": 7}))
            else:
                calls.append(("get_market_summary", {}))

    if any(k in q for k in ("推荐", "今日alpha", "今天推荐", "daily", "top", "选股", "榜单", "短名单")) \
            or ("今天" in q and "股票" in q):
        args: dict[str, Any] = {"top_k": 5}
        if model_id:
            args["model_id"] = model_id
        calls.append(("get_daily_picks", args))

    if codes and (
        any(k in q for k in ("为什么", "解释", "特征", "排名", "分数", "怎么样", "上榜"))
        or deixis
    ):
        args = {"ts_code": codes[0]}
        if model_id:
            args["model_id"] = model_id
        calls.append(("explain_prediction", args))

    if any(k in ql for k in ("模型对比", "arena", "哪个模型", "模型表现")) \
            or ("模型" in q and any(k in q for k in ("对比", "比较", "谁强", "指标", "最好"))):
        calls.append(("compare_models", {}))

    if any(k in q for k in ("持仓", "我的组合", "portfolio")):
        calls.append(("get_portfolio", {}))

    if any(k in ql for k in ("风险", "var", "cvar", "回撤", "波动", "体检")):
        calls.append(("analyze_portfolio_risk", {}))

    if any(k in q for k in ("市场", "大盘", "板块", "赚钱效应")):
        calls.append(("get_market_summary", {}))

    if term and not any(name == "explain_term" for name, _ in calls):
        if term in {"ic", "rankic", "var", "cvar", "alpha", "pred_return_5d", "shapley"}:
            if len(q) <= 24 or "是什么" in q:
                calls.insert(0, ("explain_term", {"term": term}))

    # 页面默认：说不清时优先当前页能力
    if not calls:
        page = ctx.get("page")
        if page == "risk_management":
            calls.append(("analyze_portfolio_risk", {}))
        elif page == "model_compare":
            calls.append(("compare_models", {}))
        elif page == "daily_alpha":
            args = {"top_k": 5}
            if model_id:
                args["model_id"] = model_id
            calls.append(("get_daily_picks", args))
        else:
            calls.append(("get_daily_picks", {"top_k": 5}))

    seen: set[str] = set()
    uniq: list[tuple[str, dict]] = []
    for name, args in calls:
        key = name + json.dumps(args, sort_keys=True, ensure_ascii=False)
        if key in seen:
            continue
        seen.add(key)
        uniq.append((name, args))
        if len(uniq) >= 3:
            break
    return uniq


def build_cards(tool_trace: list[dict]) -> list[dict[str, Any]]:
    """从工具结果提取前端可渲染卡片。"""
    cards: list[dict[str, Any]] = []
    for step in tool_trace:
        name = step.get("tool")
        res = step.get("result") or {}
        cards.append({
            "type": "tool_tag",
            "name": name,
            "status": res.get("status"),
            "as_of": res.get("as_of"),
            "source": res.get("source"),
        })
        if res.get("status") != "success":
            continue
        data = res.get("data")
        if name == "explain_term" and isinstance(data, dict):
            cards.append({
                "type": "term",
                "term": data.get("term"),
                "plain_zh": data.get("plain_zh"),
                "one_liner": data.get("one_liner"),
                "misconception": data.get("misconception"),
                "example": data.get("example"),
            })
        elif name == "search_stock_news" and isinstance(data, dict):
            for it in (data.get("items") or [])[:6]:
                cat = it.get("category")
                cards.append({
                    "type": "news",
                    "title": it.get("title"),
                    "published_at": it.get("published_at"),
                    "source": it.get("source"),
                    "url": it.get("url"),
                    "summary": it.get("summary"),
                    "category": cat,
                    "category_label": _CAT_ZH.get(str(cat), str(cat or "")),
                })
        elif name == "get_daily_picks" and isinstance(data, dict):
            for p in (data.get("picks") or [])[:5]:
                cards.append({
                    "type": "pick",
                    "rank": p.get("rank"),
                    "ts_code": p.get("ts_code"),
                    "name": p.get("name"),
                    "alpha_score": p.get("alpha_score"),
                    "confidence": p.get("confidence"),
                    "pred_return_5d": p.get("pred_return_5d"),
                })
        elif name == "explain_prediction" and isinstance(data, dict):
            rank = data.get("rank") or {}
            if rank.get("ts_code") or rank.get("name"):
                cards.append({
                    "type": "pick",
                    "rank": rank.get("rank"),
                    "ts_code": rank.get("ts_code"),
                    "name": rank.get("name"),
                    "alpha_score": rank.get("alpha_score"),
                    "confidence": rank.get("confidence"),
                    "pred_return_5d": rank.get("pred_return_5d"),
                })
    # tool_tag 留给 tools_used；卡片区不重复刷标签
    return [c for c in cards if c.get("type") != "tool_tag"]


def compose_answer(
    question: str,
    tool_trace: list[dict],
    page_context: dict | None = None,
) -> str:
    """无 LLM 时的助手口吻汇总（比纯报告更口语）。"""
    parts: list[str] = []
    ctx = page_context or {}
    if ctx.get("page"):
        parts.append(f"我结合了你当前在看的「{ctx.get('page')}」页面来答。")

    used = []
    for step in tool_trace:
        name = step["tool"]
        res = step["result"]
        used.append(name)
        if res.get("status") != "success":
            parts.append(f"我去查 `{name}` 时没拿到数据：{res.get('error')}")
            continue
        data = res.get("data")
        as_of = res.get("as_of")
        if name == "explain_term" and isinstance(data, dict):
            parts.append(
                f"**{data.get('term')}** 用大白话说：{data.get('plain_zh')}\n\n"
                f"一句话记住：{data.get('one_liner')}\n\n"
                f"容易误会的点：{data.get('misconception')}"
            )
        elif name == "get_daily_picks" and isinstance(data, dict):
            picks = data.get("picks") or []
            lines = [
                f"{p['rank']}. {p.get('name')}（{p.get('ts_code')}）"
                for p in picks[:5]
            ]
            parts.append(
                f"今天 Alpha 短名单前 {len(lines)} 名（截至 {as_of}，模型 `{data.get('model_id')}`）：\n"
                + "\n".join(lines)
                + f"\n\n提醒：{data.get('disclaimer')}"
            )
        elif name == "search_stock_news" and isinstance(data, dict):
            items = data.get("items") or []
            if not items:
                parts.append("近 7 天我没查到匹配的新闻或公告。")
            else:
                parts.append(
                    "我找到这些公开信息（每条都带发布时间；旧闻不要当成今天的事）："
                )
                for it in items[:5]:
                    cat = _CAT_ZH.get(str(it.get("category")), it.get("category"))
                    parts.append(
                        f"- [{cat}] {it.get('published_at')} · {it.get('source')} · {it.get('title')}"
                    )
        elif name == "analyze_portfolio_risk" and isinstance(data, dict):
            parts.append(
                f"按你当前持仓看（截至 {as_of}）：年化波动约 {data.get('annualized_volatility')}，"
                f"最大回撤约 {data.get('max_drawdown')}，95% VaR 约 {data.get('var95')}。"
            )
            tops = data.get("top_risk_contributors") or []
            if tops:
                parts.append(
                    "风险贡献靠前的是："
                    + "、".join(f"{t.get('name')}（{t.get('ts_code')}）" for t in tops[:3])
                )
        elif name == "get_portfolio" and isinstance(data, dict):
            hs = data.get("holdings") or []
            parts.append(
                f"你现在演示账户里有 {len(hs)} 只持仓，现金约 {data.get('cash')}："
                + "、".join(f"{h.get('name')}" for h in hs[:8])
            )
        elif name == "compare_models":
            parts.append(f"模型对比数据已取到（截至 {as_of}）。若要看谁更稳，优先看 RankICIR。")
        elif name == "explain_prediction" and isinstance(data, dict):
            rank = data.get("rank") or {}
            if rank:
                parts.append(
                    f"{rank.get('name')}（{rank.get('ts_code')}）今天排在第 {rank.get('rank')}，"
                    f"把握度大约 {rank.get('confidence')}。"
                )
            feats = ((data.get("explain") or {}).get("features") or [])[:4]
            if feats:
                parts.append(
                    "主要相关特征："
                    + "、".join(
                        f"{f.get('name')}"
                        for f in feats
                    )
                )
        elif name == "get_market_summary" and isinstance(data, dict):
            parts.append(f"市场摘要已更新（截至 {as_of}，状态 {data.get('market_status')}）。")
        else:
            parts.append(f"`{name}` 已查完（截至 {as_of}）。")

    if not any(s.get("result", {}).get("status") == "success" for s in tool_trace):
        parts.insert(0, "这次没有查到可用数据，你可以换个问法或稍后再试。")
    else:
        parts.insert(0, "先说结论：")

    parts.append(f"\n{_DISCLAIMER}")
    return "\n\n".join(parts)


def _llm_enabled() -> bool:
    return llm_enabled()


def _llm_chat(
    question: str,
    tool_trace: list[dict],
    page_context: dict | None = None,
    history: list[dict] | None = None,
    llm_profile: str | None = None,
) -> tuple[str | None, dict[str, Any]]:
    """强制基于工具证据生成口语化回答；返回 (answer, meta)。"""
    api_key = llm_api_key()
    if not api_key:
        return None, {"llm_enabled": False}
    base = llm_base_url()
    profile, model = resolve_llm_model(llm_profile)
    meta = {
        "llm_enabled": True,
        "llm_profile": profile,
        "llm_model": model,
        "llm_base_url": base,
    }

    evidence = [
        {"tool": s["tool"], "arguments": s.get("arguments"), "result": s["result"]}
        for s in tool_trace
    ]
    system = (
        "你是 FinSight 投研助手「终端小猫」。语气亲切、简洁、像助手而不是研报。"
        "硬规则：只能根据 tools 证据回答，禁止编造行情、新闻、指标。"
        "若证据不足，明确说没查到。"
        "解释术语必须大白话；提到新闻必须写发布时间与类别"
        "（公司公告/媒体报道/市场传闻），不能把旧新闻说成今天。"
        "pred_return_5d 只是展示映射，不是真实收益承诺。"
        "若用户说「这只/上榜」且 page_context 里有焦点股票，就按该股票答。"
        "结构：先一句结论，再 2～4 条依据（含 as_of/来源），最后提醒限制。"
        f"末尾加：{_DISCLAIMER}"
        "不要输出大段 JSON；不要重复罗列全部原始字段。"
    )
    if profile == "reasoner":
        system += "你可以做更细致的推理，但仍必须紧扣工具证据，不要编造数字。"

    payload = {
        "question": question,
        "page_context": page_context or {},
        "evidence": evidence,
        "recent_history": (history or [])[-6:],
    }
    messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": json.dumps(payload, ensure_ascii=False)},
    ]
    body = build_chat_payload(model=model, messages=messages, profile=profile)
    try:
        import requests

        resp = requests.post(
            f"{base}/chat/completions",
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json=body,
            timeout=llm_timeout_seconds(profile),
        )
        resp.raise_for_status()
        message = resp.json()["choices"][0]["message"]
        content = message.get("content") or ""
        if not str(content).strip() and message.get("reasoning_content"):
            content = message["reasoning_content"]
        return str(content).strip() or None, meta
    except Exception as exc:
        logger.warning("LLM 调用失败，回退规则引擎: %s", exc)
        meta["llm_error"] = str(exc)
        return None, meta


def _run_tools(plan: list[tuple[str, dict]]) -> list[dict]:
    tool_trace: list[dict] = []
    for name, args in plan:
        result = run_tool(name, args)
        tool_trace.append({"tool": name, "arguments": args, "result": result})
    return tool_trace


def _finalize(
    question: str,
    tool_trace: list[dict],
    page_context: dict | None,
    history: list[dict] | None,
    llm_profile: str | None = None,
) -> dict[str, Any]:
    engine = "rules"
    answer = compose_answer(question, tool_trace, page_context=page_context)
    llm_meta: dict[str, Any] = {"llm_enabled": _llm_enabled()}
    if _llm_enabled():
        llm_answer, llm_meta = _llm_chat(
            question,
            tool_trace,
            page_context=page_context,
            history=history,
            llm_profile=llm_profile,
        )
        if llm_answer:
            answer = llm_answer
            engine = "llm+tools"

    successful = [s for s in tool_trace if s["result"].get("status") == "success"]
    success = bool(successful)
    mood = "happy" if success else "confused"
    if any(s["tool"] == "search_stock_news" for s in tool_trace):
        mood = "curious" if success else "confused"
    # 一次问答里成功串起 ≥2 个工具，说明是复杂/综合任务，用更兴奋的表情反馈
    if len(successful) >= 2:
        mood = "excited"
    cards = build_cards(tool_trace)
    profile, model = resolve_llm_model(llm_profile)
    return {
        "answer": answer,
        "mood": mood,
        "tools_used": [s["tool"] for s in tool_trace],
        "tool_trace": tool_trace,
        "cards": cards,
        "engine": engine,
        "disclaimer": _DISCLAIMER,
        "page_context_used": bool(page_context),
        "available_tools": [t["name"] for t in TOOL_SPECS],
        "llm_enabled": _llm_enabled(),
        "llm_profile": llm_meta.get("llm_profile") or profile,
        "llm_model": llm_meta.get("llm_model") or model,
        "llm_error": llm_meta.get("llm_error"),
    }


def chat(
    question: str,
    history: list[dict] | None = None,
    page_context: dict | None = None,
    llm_profile: str | None = None,
) -> dict[str, Any]:
    """Agent 入口：先规划并执行工具，再生成回答（LLM 可选，但不可跳过工具）。"""
    q = (question or "").strip()
    if not q:
        profile, model = resolve_llm_model(llm_profile)
        return {
            "answer": "请先输入问题。例如：今天推荐谁？这只为什么上榜？VaR 是什么？",
            "mood": "idle",
            "tools_used": [],
            "tool_trace": [],
            "cards": [],
            "engine": "none",
            "disclaimer": _DISCLAIMER,
            "page_context_used": False,
            "llm_enabled": _llm_enabled(),
            "llm_profile": profile,
            "llm_model": model,
        }

    plan = plan_tools(q, page_context=page_context)
    tool_trace = _run_tools(plan)
    return _finalize(q, tool_trace, page_context, history, llm_profile=llm_profile)


def chat_events(
    question: str,
    history: list[dict] | None = None,
    page_context: dict | None = None,
    llm_profile: str | None = None,
) -> Iterator[dict[str, Any]]:
    """流式事件：thinking → tool_* → token* → done。"""
    q = (question or "").strip()
    yield {"event": "thinking", "mood": "thinking", "message": "正在理解问题…"}
    if not q:
        done = chat(q, llm_profile=llm_profile)
        yield {"event": "done", **done}
        return

    yield {"event": "thinking", "mood": "thinking", "message": "正在选择工具…"}
    plan = plan_tools(q, page_context=page_context)
    tool_trace: list[dict] = []
    for name, args in plan:
        yield {
            "event": "tool_start",
            "mood": "thinking",
            "tool": name,
            "arguments": args,
            "message": f"正在调用 {name}…",
        }
        result = run_tool(name, args)
        tool_trace.append({"tool": name, "arguments": args, "result": result})
        yield {
            "event": "tool_done",
            "tool": name,
            "status": result.get("status"),
            "as_of": result.get("as_of"),
        }

    profile, model = resolve_llm_model(llm_profile)
    yield {
        "event": "thinking",
        "mood": "thinking",
        "message": f"正在整理回答（{profile} · {model}）…",
    }
    final = _finalize(q, tool_trace, page_context, history, llm_profile=llm_profile)
    text = final.get("answer") or ""
    buf = ""
    for ch in text:
        buf += ch
        if len(buf) >= 24 or ch in "。！？\n":
            yield {"event": "token", "delta": buf}
            buf = ""
    if buf:
        yield {"event": "token", "delta": buf}
    yield {"event": "done", **final}
