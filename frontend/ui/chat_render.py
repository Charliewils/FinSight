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

_PHASE_META = {
    "thinking": (
        ("智能投资助手正在想", "Your Stock Advisor is thinking"),
        ("解析问题 · 选择工具", "Parsing question · picking tools"),
        ("THINK", "THINK"),
        "sparkles",
    ),
    "tool": (
        ("智能投资助手正在思考", "Your Stock Advisor is checking tools"),
        ("先调工具，再组织回答", "Tools first, then compose the answer"),
        ("TOOLS", "TOOLS"),
        "search",
    ),
    "typing": (
        ("智能投资助手正在写回答", "Your Stock Advisor is writing"),
        ("依据已经齐了，正在组织结论", "Evidence ready — composing the answer"),
        ("WRITE", "WRITE"),
        "pencil",
    ),
    "done": (
        ("查完啦", "Done"),
        ("可以看下面的回答了", "Your answer is ready below"),
        ("DONE", "DONE"),
        "circle-check",
    ),
    "error": (
        ("这次没查到", "Something went wrong"),
        ("后端异常或接口不可用", "Backend unavailable or request failed"),
        ("ERROR", "ERROR"),
        "circle-alert",
    ),
}

# 竖立弹窗用短标题，避免窄栏撑破
_PHASE_META_COMPACT = {
    "thinking": (
        ("思考中", "Thinking"),
        ("解析问题 · 选工具", "Parse · pick tools"),
        ("THINK", "THINK"),
        "sparkles",
    ),
    "tool": (
        ("思考中", "Checking"),
        ("先调工具取证", "Tools first"),
        ("TOOLS", "TOOLS"),
        "search",
    ),
    "typing": (
        ("写回答中", "Writing"),
        ("正在组织结论", "Composing answer"),
        ("WRITE", "WRITE"),
        "pencil",
    ),
    "done": (
        ("查完啦", "Done"),
        ("可以看下面的回答", "Answer ready below"),
        ("DONE", "DONE"),
        "circle-check",
    ),
    "error": (
        ("这次没查到", "Something went wrong"),
        ("后端异常或接口不可用", "Backend unavailable"),
        ("ERROR", "ERROR"),
        "circle-alert",
    ),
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


def tool_label(name: str | None) -> str:
    key = str(name or "")
    zh, en = _TOOL_LABEL.get(key, (key or "—", key or "—"))
    return tr(zh, en)


class ThinkingPanel:
    """智能投资助手回答等待态：轨道步骤 + 轻动效，替代裸 st.status。"""

    def __init__(
        self,
        slot=None,
        *,
        context_note: str | None = None,
        compact: bool = False,
    ) -> None:
        self._slot = slot if slot is not None else st.empty()
        self.compact = compact
        self.phase = "thinking"
        self.title = ""
        self.subtitle = ""
        self.context_note = (context_note or "").strip()
        self.steps: list[dict[str, str]] = []
        self.set_phase("thinking")
        if self.context_note:
            self.add_step(
                "context",
                tr("已带上当前页上下文", "Page context attached"),
                state="done",
                meta="CTX",
            )
        self.add_step(
            "parse",
            tr("解析问题", "Parse question"),
            state="active",
            meta="01",
        )

    def _phase_meta(self, phase: str):
        table = _PHASE_META_COMPACT if self.compact else _PHASE_META
        return table.get(phase) or table["thinking"]

    def set_phase(self, phase: str, *, subtitle: str | None = None) -> None:
        meta = self._phase_meta(phase)
        self.phase = phase
        self.title = tr(meta[0][0], meta[0][1])
        self.subtitle = subtitle if subtitle is not None else tr(meta[1][0], meta[1][1])
        self.render()

    def add_step(
        self,
        key: str,
        label: str,
        *,
        state: str = "pending",
        meta: str = "",
    ) -> None:
        for step in self.steps:
            if step["key"] == key:
                step["label"] = label
                step["state"] = state
                if meta:
                    step["meta"] = meta
                self.render()
                return
        self.steps.append(
            {
                "key": key,
                "label": label,
                "state": state,
                "meta": meta,
            }
        )
        self.render()

    def update_step(self, key: str, *, label: str | None = None, state: str | None = None, meta: str | None = None) -> None:
        for step in self.steps:
            if step["key"] == key:
                if label is not None:
                    step["label"] = label
                if state is not None:
                    step["state"] = state
                if meta is not None:
                    step["meta"] = meta
                self.render()
                return

    def mark_active_done(self) -> None:
        for step in self.steps:
            if step["state"] == "active":
                step["state"] = "done"
        self.render()

    def on_thinking(self, message: str | None = None) -> None:
        self.mark_active_done()
        note = (message or "").strip()
        self.set_phase("thinking", subtitle=note or None)
        self.update_step("parse", state="done")
        self.add_step(
            "think",
            note or tr("理解问题 / 选择工具", "Understand question / pick tools"),
            state="active",
            meta="…",
        )

    def on_tool_start(self, tool: str | None) -> None:
        self.mark_active_done()
        label = tool_label(tool)
        self.set_phase(
            "tool",
            subtitle=tr(f"正在调用「{label}」", f"Calling “{label}”"),
        )
        self.add_step(
            f"tool:{tool}",
            tr(f"调用 {label}", f"Call {label}"),
            state="active",
            meta="RUN",
        )

    def on_tool_done(self, tool: str | None, status: str | None = None) -> None:
        ok = str(status or "success").lower() in {"success", "ok", "done", ""}
        label = tool_label(tool)
        self.update_step(
            f"tool:{tool}",
            label=tr(
                f"{label} · {'完成' if ok else status or '失败'}",
                f"{label} · {'done' if ok else status or 'failed'}",
            ),
            state="done" if ok else "error",
            meta="OK" if ok else "ERR",
        )

    def on_typing(self) -> None:
        if self.phase == "typing":
            return
        self.mark_active_done()
        self.add_step(
            "compose",
            tr("组织回答", "Compose answer"),
            state="active",
            meta="…",
        )
        self.set_phase("typing")

    def on_done(self, *, engine: str | None = None, model: str | None = None) -> None:
        self.mark_active_done()
        bits = []
        if engine:
            bits.append(str(engine))
        if model:
            bits.append(str(model))
        detail = " · ".join(bits) if bits else None
        self.set_phase(
            "done",
            subtitle=detail or tr("可以看下面的回答了", "Your answer is ready below"),
        )

    def on_error(self, message: str | None = None) -> None:
        self.mark_active_done()
        self.add_step(
            "error",
            message or tr("请求失败", "Request failed"),
            state="error",
            meta="ERR",
        )
        self.set_phase("error", subtitle=message)

    def clear(self) -> None:
        self._slot.empty()

    def render(self) -> None:
        meta = self._phase_meta(self.phase)
        # 图标用 CSS mask（data-icon），避免 st.html 把内联 SVG 清掉后「查完啦」无图标
        icon_key = html.escape(str(meta[3] or "sparkles"))
        live = tr(meta[2][0], meta[2][1])
        steps_html: list[str] = []
        for step in self.steps[-6:]:
            steps_html.append(
                f"""
                <div class="fs-chat-think__step" data-state="{html.escape(step['state'])}">
                  <span class="fs-chat-think__dot" aria-hidden="true"></span>
                  <span>{html.escape(step['label'])}</span>
                  <em>{html.escape(step.get('meta') or '')}</em>
                </div>
                """
            )
        compose = """
          <div class="fs-chat-think__compose" aria-hidden="true">
            <div class="fs-chat-think__type">
              <span>{writing}</span>
              <b><i></i><i></i><i></i></b>
            </div>
            <div class="fs-chat-think__bars"><span></span><span></span><span></span></div>
          </div>
        """.format(writing=html.escape(tr("正在落笔…", "Writing…")))
        compact_attr = ' data-compact="1"' if self.compact else ""
        self._slot.html(
            f"""
            <section class="fs-chat-think" data-phase="{html.escape(self.phase)}"{compact_attr}
                     role="status" aria-live="polite" aria-busy="{"false" if self.phase in {"done", "error"} else "true"}">
              <div class="fs-chat-think__head">
                <div class="fs-chat-think__orb" data-icon="{icon_key}" aria-hidden="true">
                  <span class="fs-chat-think__glyph"></span>
                </div>
                <div class="fs-chat-think__copy">
                  <strong>{html.escape(self.title)}</strong>
                  <small>{html.escape(self.subtitle)}</small>
                </div>
                <span class="fs-chat-think__live"><i></i>{html.escape(live)}</span>
              </div>
              <div class="fs-chat-think__steps">{"".join(steps_html)}</div>
              {compose}
            </section>
            """
        )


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
    # Streamlit 1.5x+ 会把 markdown 里的自定义 HTML 当纯文本；用 st.html 渲染卡片/标签。
    st.html(f'<div class="fs-chat-tags">{"".join(chips)}</div>')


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
    st.html(f'<div class="fs-chat-cards">{"".join(blocks)}</div>')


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
