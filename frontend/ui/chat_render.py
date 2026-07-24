"""终端小猫回答渲染：工具标签、新闻/术语卡片、伪流式输出。"""
from __future__ import annotations

import html
import time
from typing import Any, Iterable

import streamlit as st

from frontend.i18n import tr

_CAT_ZH = {
    "company_announcement": "公司公告",
    "media_report": "媒体报道",
    "market_rumor": "市场传闻",
}

_TOOL_LABEL = {
    "get_daily_picks": ("今日推荐", "Daily picks"),
    "explain_prediction": ("个股解释", "Explain pick"),
    "compare_models": ("模型对比", "Models"),
    "get_portfolio": ("持仓", "Portfolio"),
    "analyze_portfolio_risk": ("组合风险", "Risk"),
    "get_market_summary": ("市场摘要", "Market"),
    "explain_term": ("术语", "Term"),
    "search_stock_news": ("新闻搜索", "News"),
}


def normalize_message(item: Any) -> dict[str, Any]:
    """兼容旧版 (role, text) 与新版 dict。"""
    if isinstance(item, dict):
        return {
            "role": item.get("role") or "assistant",
            "content": item.get("content") or "",
            "cards": item.get("cards") or [],
            "tools_used": item.get("tools_used") or [],
            "engine": item.get("engine"),
        }
    if isinstance(item, (tuple, list)) and len(item) >= 2:
        role, content = item[0], item[1]
        if isinstance(content, dict):
            return normalize_message({"role": role, **content})
        return {"role": role, "content": str(content), "cards": [], "tools_used": [], "engine": None}
    return {"role": "assistant", "content": str(item), "cards": [], "tools_used": [], "engine": None}


def iter_stream_chunks(text: str, *, chunk_chars: int = 18) -> Iterable[str]:
    """按中英文标点切块，供 st.write_stream 使用。"""
    text = text or ""
    buf = ""
    for ch in text:
        buf += ch
        if len(buf) >= chunk_chars or ch in "。！？；\n.!?;":
            yield buf
            buf = ""
            time.sleep(0.012)
    if buf:
        yield buf


def render_tool_tags(tools: list[str]) -> None:
    if not tools:
        return
    chips = []
    for name in tools:
        zh, en = _TOOL_LABEL.get(name, (name, name))
        label = html.escape(tr(zh, en))
        chips.append(f'<span class="fs-chat-tag">{label}</span>')
    st.markdown(
        f'<div class="fs-chat-tags">{"".join(chips)}</div>',
        unsafe_allow_html=True,
    )


def render_cards(cards: list[dict[str, Any]]) -> None:
    if not cards:
        return
    blocks: list[str] = []
    for card in cards:
        ctype = card.get("type")
        if ctype == "news":
            cat = card.get("category_label") or _CAT_ZH.get(
                str(card.get("category") or ""), str(card.get("category") or "")
            )
            title = html.escape(str(card.get("title") or ""))
            source = html.escape(str(card.get("source") or ""))
            published = html.escape(str(card.get("published_at") or ""))
            url = str(card.get("url") or "")
            summary = html.escape(str(card.get("summary") or "")[:120])
            link = (
                f'<a class="fs-chat-card__link" href="{html.escape(url)}" target="_blank" rel="noopener">打开</a>'
                if url else ""
            )
            blocks.append(
                f"""
                <article class="fs-chat-card fs-chat-card--news">
                  <div class="fs-chat-card__meta">
                    <span class="fs-chat-pill fs-chat-pill--{html.escape(str(card.get('category') or 'media_report'))}">{html.escape(str(cat))}</span>
                    <span>{published}</span>
                    <span>{source}</span>
                  </div>
                  <h4>{title}</h4>
                  {f'<p>{summary}</p>' if summary else ''}
                  {link}
                </article>
                """
            )
        elif ctype == "term":
            term = html.escape(str(card.get("term") or ""))
            plain = html.escape(str(card.get("plain_zh") or ""))
            one = html.escape(str(card.get("one_liner") or ""))
            miss = html.escape(str(card.get("misconception") or ""))
            example = html.escape(str(card.get("example") or ""))
            blocks.append(
                f"""
                <article class="fs-chat-card fs-chat-card--term">
                  <div class="fs-chat-card__meta"><span class="fs-chat-pill">术语</span><strong>{term}</strong></div>
                  <p class="fs-chat-card__plain">{plain}</p>
                  {f'<p class="fs-chat-card__one">{one}</p>' if one else ''}
                  {f'<p class="fs-chat-card__tip"><b>易错</b> · {miss}</p>' if miss else ''}
                  {f'<p class="fs-chat-card__tip"><b>例子</b> · {example}</p>' if example else ''}
                </article>
                """
            )
        elif ctype == "pick":
            name = html.escape(str(card.get("name") or card.get("ts_code") or ""))
            code = html.escape(str(card.get("ts_code") or ""))
            rank = card.get("rank") or "—"
            conf = card.get("confidence")
            conf_s = f"{float(conf):.0%}" if isinstance(conf, (int, float)) else "—"
            alpha = card.get("alpha_score")
            alpha_s = f"{float(alpha):.3f}" if isinstance(alpha, (int, float)) else "—"
            blocks.append(
                f"""
                <article class="fs-chat-card fs-chat-card--pick">
                  <div class="fs-chat-card__meta"><span class="fs-chat-pill">#{rank}</span><code>{code}</code></div>
                  <h4>{name}</h4>
                  <p>α {alpha_s} · 把握 {conf_s}</p>
                </article>
                """
            )
    if not blocks:
        return
    st.markdown(
        f'<div class="fs-chat-cards">{"".join(blocks)}</div>',
        unsafe_allow_html=True,
    )


def render_assistant_message(
    payload: dict[str, Any],
    *,
    stream: bool = False,
) -> None:
    """渲染一条助手消息；stream=True 时伪流式输出正文。"""
    tools = payload.get("tools_used") or []
    render_tool_tags(tools)
    content = payload.get("content") or ""
    if stream and content:
        st.write_stream(iter_stream_chunks(content))
    elif content:
        st.markdown(content)
    render_cards(payload.get("cards") or [])
    engine = payload.get("engine")
    model = payload.get("llm_model")
    profile = payload.get("llm_profile")
    if engine or model:
        bits = [tr(f"引擎 · {engine}", f"engine · {engine}")] if engine else []
        if profile or model:
            bits.append(f"{profile or '—'} / {model or '—'}")
        st.caption(" · ".join(bits))
