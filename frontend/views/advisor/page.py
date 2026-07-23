"""财务顾问页面骨架。"""
import streamlit as st

from frontend.i18n import tr
from frontend.ui import empty_state, metric_grid, page_header, section_title


def render() -> None:
    page_header(
        tr("财务顾问", "Financial Advisor"),
        tr("问卷画像 · 规则建议 · RAG 对话 — 可解释的个人财务台。",
           "Questionnaire profiles, rule-based guidance, and RAG chat in an explainable finance workspace."),
        eyebrow="Advisor · Desk",
        icon="message-square",
        status=tr("框架阶段", "SKELETON"),
    )
    metric_grid([
        {"label": tr("画像库", "Profile Library"), "value": "7 Personas", "icon": "user", "tone": "signal"},
        {"label": tr("问卷规模", "Questionnaire"), "value": "12–15",
         "delta": tr("题", "questions"), "icon": "layout-dashboard"},
        {"label": "API", "value": "/advisor/*", "delta": "501", "icon": "cpu", "tone": "ask"},
        {"label": tr("解释层", "Explanation Layer"), "value": "XAI",
         "delta": tr("为什么", "Why"), "icon": "sparkles",
         "tone": "bid"},
    ])
    section_title(tr("待实现", "Roadmap"), "ROADMAP")
    empty_state(
        tr("模块骨架已就位", "Module skeleton is ready"),
        tr(
            "问卷表单 · 画像分类结果 · 结构化建议与「为什么」折叠框 · "
            "多轮对话（RAG + tool-use）。后端接口当前返回 501。",
            "Planned: questionnaire, profile classification, structured recommendations with explanations, "
            "and multi-turn conversations using RAG and tools. The backend currently returns 501.",
        ),
        icon="message-square",
    )
