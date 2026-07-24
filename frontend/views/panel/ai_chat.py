"""完整对话页：终端小猫 / AI 投研助手。"""
from __future__ import annotations

import streamlit as st

from frontend.i18n import tr
from frontend.ui import alert_row, page_header
from frontend.ui.agent_context import context_caption, get_agent_context
from frontend.ui.agent_stream import stream_chat_events
from frontend.ui.chat_render import normalize_message, render_assistant_message
from frontend.ui.desk_pet import push_pet_mood


_SUGGESTIONS = [
    ("今天推荐哪几只股票？", "What are today's top picks?"),
    ("这只为什么上榜？", "Why is this name ranked?"),
    ("RankIC 是什么？说人话。", "What is RankIC in plain language?"),
    ("我的组合现在风险怎样？", "How risky is my portfolio now?"),
    ("600519 最近有什么新闻？", "Any recent news on 600519?"),
]


def render() -> None:
    page_header(
        tr("Anya · 投研助手", "Ning · Research Agent"),
        tr(
            "先调工具取证，再组织回答；会感知你当前所在页面。",
            "Tools first, then an answer — aware of your current page.",
        ),
        eyebrow="Panel · AI Desk",
        icon="bot",
        status="AGENT",
    )
    alert_row(
        tr(
            "回答基于系统只读工具与公开资讯；新闻会标注发布时间与类别。仅供研究参考，不构成投资建议。",
            "Answers use read-only tools and public news with timestamps. For research only.",
        ),
        level="info",
        icon="info",
    )

    st.session_state.setdefault("chat_history", [])
    st.session_state.setdefault("_fs_pet_chat", [])
    st.session_state.setdefault("_fs_pet_mood", "idle")
    st.session_state.setdefault("_fs_chat_pending", None)
    st.session_state.setdefault("_fs_chat_stream", None)

    ctx = get_agent_context()
    cap = context_caption(ctx)
    if cap:
        st.info(cap)
    else:
        st.caption(tr(
            "提示：先打开「每日 Alpha / 组合风险 / 模型对比」再来问「这只为什么上榜」，小猫会带上页面上下文。",
            "Tip: open Alpha / Risk / Model pages first so “why this name?” has page context.",
        ))

    st.session_state.setdefault("_fs_llm_profile", "chat")
    st.segmented_control(
        tr("模型档位", "LLM profile"),
        options=["chat", "reasoner"],
        key="_fs_llm_profile",
        format_func=lambda v: tr(
            "快速对话 · deepseek-chat" if v == "chat" else "强推理 · deepseek-reasoner",
            "Fast · deepseek-chat" if v == "chat" else "Reasoner · deepseek-reasoner",
        ),
        width="stretch",
    )

    cols = st.columns(len(_SUGGESTIONS))
    for col, (zh, en) in zip(cols, _SUGGESTIONS):
        with col:
            if st.button(tr(zh, en), use_container_width=True):
                st.session_state._fs_chat_pending = tr(zh, en)
                st.rerun()

    pending = st.session_state.pop("_fs_chat_pending", None)
    stream_payload = st.session_state.pop("_fs_chat_stream", None)
    if pending:
        _append_exchange(pending)
        st.session_state._fs_chat_stream = st.session_state.chat_history[-1]
        st.rerun()

    for i, raw in enumerate(st.session_state.chat_history):
        msg = normalize_message(raw)
        with st.chat_message(msg["role"], avatar="🐱" if msg["role"] == "assistant" else "🧑"):
            if msg["role"] == "assistant":
                is_latest = (
                    stream_payload is not None
                    and i == len(st.session_state.chat_history) - 1
                )
                render_assistant_message(msg, stream=bool(is_latest))
            else:
                st.markdown(msg["content"])

    if question := st.chat_input(
        tr(
            "问问小猫：这只为什么上榜、术语、风险，或股票新闻…",
            "Ask kitty: why this rank, terms, risk, or news…",
        )
    ):
        st.session_state._fs_chat_pending = question
        st.rerun()


def _append_exchange(question: str) -> None:
    st.session_state.chat_history.append({"role": "user", "content": question})
    history = [
        {"role": normalize_message(m)["role"], "content": normalize_message(m)["content"]}
        for m in st.session_state.chat_history[:-1]
    ][-8:]
    ctx = get_agent_context()
    profile = st.session_state.get("_fs_llm_profile") or "chat"
    pet_slot = st.empty()
    push_pet_mood("thinking", pet_slot)

    with st.status(tr("小猫思考中…", "Kitty is thinking…"), expanded=True) as status:
        status.write(tr("解析问题 / 读取当前页上下文", "Parse question / page context"))
        if ctx:
            status.write(context_caption(ctx))
        answer = ""
        cards: list = []
        tools: list = []
        engine = "rules"
        llm_profile_used = None
        llm_model_used = None
        mood_final = "happy"
        try:
            for event in stream_chat_events(
                question, history=history, page_context=ctx, llm_profile=profile
            ):
                etype = event.get("event")
                if etype == "thinking":
                    push_pet_mood("thinking", pet_slot)
                    status.write(event.get("message") or "…")
                elif etype == "tool_start":
                    push_pet_mood("thinking", pet_slot)
                    status.write(tr(f"正在调用 {event.get('tool')}…", f"Calling {event.get('tool')}…"))
                elif etype == "tool_done":
                    status.write(
                        tr(
                            f"{event.get('tool')} 完成（{event.get('status')}）",
                            f"{event.get('tool')} done ({event.get('status')})",
                        )
                    )
                elif etype == "token":
                    push_pet_mood("typing", pet_slot)
                    answer += event.get("delta") or ""
                elif etype == "done":
                    answer = event.get("answer") or answer
                    cards = event.get("cards") or []
                    tools = event.get("tools_used") or []
                    engine = event.get("engine") or "rules"
                    llm_profile_used = event.get("llm_profile")
                    llm_model_used = event.get("llm_model")
                    mood_final = event.get("mood") or "happy"
                elif etype == "error":
                    raise RuntimeError(event.get("error") or "unknown stream error")

            if tools:
                status.write(tr(f"已调用：{', '.join(tools)}", f"Used: {', '.join(tools)}"))
            status.write(
                tr(
                    f"引擎 {engine} · {llm_model_used or '—'}",
                    f"engine {engine} · {llm_model_used or '—'}",
                )
            )
            status.update(label=tr("完成", "Done"), state="complete")
            assistant = {
                "role": "assistant",
                "content": answer or tr("没有查到。", "No data."),
                "cards": cards,
                "tools_used": tools,
                "engine": engine,
                "llm_profile": llm_profile_used,
                "llm_model": llm_model_used,
            }
            push_pet_mood(mood_final, pet_slot)
        except Exception as exc:
            status.update(label=tr("出错了", "Failed"), state="error")
            assistant = {
                "role": "assistant",
                "content": tr(f"后端未启动或接口异常：{exc}", f"Backend unavailable: {exc}"),
                "cards": [],
                "tools_used": [],
                "engine": "error",
            }
            push_pet_mood("confused", pet_slot)
    st.session_state.chat_history.append(assistant)
    st.session_state._fs_pet_chat = list(st.session_state.chat_history)
