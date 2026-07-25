"""Streamlit front-end entry point for the FinSight research workspace."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import streamlit as st

from frontend.i18n import tr
from frontend.ui.components import apply_theme
from frontend.ui.desk_pet import render_desk_pet
from frontend.ui.nav import side_nav
from frontend.views.panel import ai_chat, daily_picks, model_compare, risk_management, stubs

st.set_page_config(
    page_title="FinSight Research",
    page_icon="◈",
    layout="wide",
    initial_sidebar_state="expanded",
)

apply_theme()

MODULES = ("panel",)

PANEL_PAGES = {
    "market_overview": stubs.market_overview,
    "daily_alpha": daily_picks.render,
    "model_compare": model_compare.render,
    "risk_management": None,
    "ai_analyst": ai_chat.render,
}

PAGE_LABELS = {
    "market_overview": ("市场概览", "Market Overview"),
    "daily_alpha": ("每日股票推荐", "Daily Stock Recommendations"),
    "model_compare": ("模型对比", "Model Arena"),
    "risk_management": ("组合风险管理", "Portfolio Risk Check"),
    "ai_analyst": ("智能投资助手", "Your Stock Advisor"),
}


@st.fragment(run_every=0.2)
def _page_transition(page_name: str) -> None:
    """Finish one lightweight run before starting the destination page."""
    page_label = tr(*PAGE_LABELS.get(page_name, ("页面", "page")))
    st.markdown(
        f"""
        <section class="fs-page-transition" role="status" aria-live="polite">
          <span class="fs-page-transition__mark"></span>
          <div>
            <strong>{tr('正在打开', 'Opening ')}{page_label}</strong>
            <small>{tr('正在准备最新内容…', 'Preparing the latest content…')}</small>
          </div>
        </section>
        """,
        unsafe_allow_html=True,
    )
    if st.session_state.get("_fs_page_transition_cycle") == page_name:
        st.session_state["_fs_page_transition_ready"] = page_name
        st.session_state.pop("_fs_page_transition_cycle", None)
        st.rerun(scope="app")
    st.session_state["_fs_page_transition_cycle"] = page_name

_, page_name = side_nav(
    modules=MODULES,
    panel_pages=list(PANEL_PAGES),
    default_module="panel",
    default_page="model_compare",
)

page_name = page_name if page_name in PANEL_PAGES else "risk_management"

# Streamlit only removes stale elements when a script run finishes.  Rendering
# the destination and then waiting on its API therefore leaves the previous
# page visible below the new skeleton.  A deliberately tiny transition run
# completes first, clears that stale DOM, and immediately starts the real run.
page_host = st.empty()
page_host.empty()
transition_page = st.session_state.get("_fs_page_transition")
if transition_page == page_name:
    if st.session_state.get("_fs_page_transition_ready") == page_name:
        st.session_state.pop("_fs_page_transition", None)
        st.session_state.pop("_fs_page_transition_ready", None)
    else:
        with page_host.container():
            _page_transition(page_name)
        # This run must end normally so Streamlit removes every stale element.
        # The scheduled fragment above starts the destination on the next run.
        st.stop()

with page_host.container():
    if page_name == "risk_management":
        risk_management.render()
    else:
        PANEL_PAGES[page_name]()

# 全局桌宠：任意页面可点开智能投资助手
render_desk_pet()
