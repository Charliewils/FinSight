"""Streamlit 前端入口：两大模块 panel / game。"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import streamlit as st

from frontend.ui import apply_theme
from frontend.ui.nav import top_nav
from frontend.views import game
from frontend.views.panel import daily_picks, model_compare, risk_management, stubs

st.set_page_config(
    page_title="FinSight Research",
    page_icon="◈",
    layout="wide",
    initial_sidebar_state="collapsed",
)

apply_theme()

MODULES = ("panel", "game")

PANEL_PAGES = {
    "market_overview": stubs.market_overview,
    "daily_alpha": daily_picks.render,
    "model_compare": model_compare.render,
    "risk_management": None,
}

module, page_name = top_nav(
    modules=MODULES,
    panel_pages=list(PANEL_PAGES),
    default_module="panel",
    default_page="model_compare",
)

if module == "panel":
    page_name = page_name if page_name in PANEL_PAGES else "risk_management"
    if page_name == "risk_management":
        risk_management.render()
    else:
        PANEL_PAGES[page_name]()
else:
    game.render()
