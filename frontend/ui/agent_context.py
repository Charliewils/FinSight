"""跨页面投研 Agent 上下文（供终端小猫感知当前页）。"""
from __future__ import annotations

from typing import Any

import streamlit as st

_KEY = "_fs_agent_context"


def set_agent_context(payload: dict[str, Any]) -> None:
    """写入精简页面上下文；只保留演示所需字段。"""
    clean = {k: v for k, v in (payload or {}).items() if v is not None}
    st.session_state[_KEY] = clean


def get_agent_context() -> dict[str, Any]:
    ctx = st.session_state.get(_KEY)
    return dict(ctx) if isinstance(ctx, dict) else {}


def clear_agent_context() -> None:
    st.session_state.pop(_KEY, None)


def context_caption(ctx: dict[str, Any] | None = None) -> str:
    """弹层顶部一句「当前感知」。"""
    ctx = ctx if ctx is not None else get_agent_context()
    if not ctx:
        return ""
    page = ctx.get("page")
    if page == "daily_alpha":
        picks = ctx.get("top_picks") or []
        names = "、".join(
            f"{p.get('name') or p.get('ts_code')}" for p in picks[:3]
        )
        model = ctx.get("model_id") or "—"
        as_of = ctx.get("as_of") or "—"
        return f"当前页：每日 Alpha · 模型 {model} · 截至 {as_of}" + (
            f" · Top：{names}" if names else ""
        )
    if page == "risk_management":
        n = ctx.get("n_holdings")
        as_of = ctx.get("as_of") or "—"
        return f"当前页：组合风险 · 持仓 {n or '—'} 只 · 截至 {as_of}"
    if page == "model_compare":
        metric = ctx.get("primary_metric") or "rank_icir"
        leader = ctx.get("leader_label") or "—"
        return f"当前页：模型对比 · 主指标 {metric} · 领先 {leader}"
    return f"当前页：{page or 'unknown'}"
