"""财务顾问页面骨架。"""
import streamlit as st

from frontend.ui import empty_state, metric_grid, page_header, section_title


def render() -> None:
    page_header(
        "财务顾问",
        "问卷画像 · 规则建议 · RAG 对话 — 可解释的个人财务台。",
        eyebrow="Advisor · Desk",
        icon="message-square",
        status="SKELETON",
    )
    metric_grid([
        {"label": "画像库", "value": "7 Personas", "icon": "user", "tone": "signal"},
        {"label": "问卷规模", "value": "12–15", "delta": "题", "icon": "layout-dashboard"},
        {"label": "API", "value": "/advisor/*", "delta": "501", "icon": "cpu", "tone": "ask"},
        {"label": "解释层", "value": "XAI", "delta": "为什么", "icon": "sparkles",
         "tone": "bid"},
    ])
    section_title("待实现", "ROADMAP")
    empty_state(
        "模块骨架已就位",
        "问卷表单 · 画像分类结果 · 结构化建议与「为什么」折叠框 · "
        "多轮对话（RAG + tool-use）。后端接口当前返回 501。",
        icon="message-square",
    )
