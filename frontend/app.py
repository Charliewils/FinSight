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

MODULES = ("panel", "game", "advisor")

PANEL_INVESTOR = {
    "market_overview": stubs.market_overview,
    "daily_alpha": daily_picks.render,
    "risk_management": None,
}

PANEL_RESEARCHER = {
    "market_overview": stubs.market_overview,
    "daily_alpha": daily_picks.render,
    "model_lab": model_lab.render,
    "model_registry": stubs.model_registry,
    "risk_management": None,
}

module, role, page_name = top_nav(
    modules=MODULES,
    panel_pages_by_role={
        "investor": list(PANEL_INVESTOR),
        "researcher": list(PANEL_RESEARCHER),
    },
    default_module="panel",
    default_role="researcher",
    default_page="model_lab",
)

if module == "panel":
    role = role or "investor"
    pages = PANEL_INVESTOR if role == "investor" else PANEL_RESEARCHER
    page_name = page_name if page_name in pages else "risk_management"
    if page_name == "risk_management":
        risk_management.render(role)
    else:
        pages[page_name]()
elif module == "game":
    game.render()
else:
    advisor.render()
