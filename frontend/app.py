"""Streamlit 前端入口：三大模块 panel / game / advisor。"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import streamlit as st

from frontend.ui import apply_theme
from frontend.ui.nav import top_nav
from frontend.views import advisor, game
from frontend.views.panel import daily_picks, model_lab, risk_management, stubs

st.set_page_config(
    page_title="FinSight Research",
    page_icon="◈",
    layout="wide",
    initial_sidebar_state="collapsed",
)

apply_theme()

MODULES = {
    "投研面板": "panel",
    "Market Detective": "game",
    "财务顾问": "advisor",
}

PANEL_INVESTOR = {
    "市场概览": stubs.market_overview,
    "每日 Alpha 推荐": daily_picks.render,
    "组合风险管理": None,
    "AI 分析师": stubs.ai_analyst,
}

PANEL_RESEARCHER = {
    "市场概览": stubs.market_overview,
    "每日 Alpha 推荐": daily_picks.render,
    "模型实验室": model_lab.render,
    "策略模拟器": stubs.simulator,
    "模型管理/注册": stubs.model_registry,
    "组合风险管理": None,
    "AI 分析师": stubs.ai_analyst,
}

module_label, role, page_name = top_nav(
    modules=list(MODULES),
    panel_pages_by_role={
        "投资者": list(PANEL_INVESTOR),
        "研究员": list(PANEL_RESEARCHER),
    },
    default_module="投研面板",
    default_page="组合风险管理",
)

module = MODULES[module_label]

if module == "panel":
    role = role or "投资者"
    pages = PANEL_INVESTOR if role == "投资者" else PANEL_RESEARCHER
    page_name = page_name if page_name in pages else "组合风险管理"
    if page_name == "组合风险管理":
        risk_management.render(role)
    else:
        pages[page_name]()
elif module == "game":
    game.render()
else:
    advisor.render()
