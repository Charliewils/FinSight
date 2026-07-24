"""Streamlit front-end entry point for the FinSight research workspace."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import streamlit as st

from frontend.ui import apply_theme
from frontend.ui.nav import side_nav
from frontend.views.panel import daily_picks, model_compare, risk_management, stubs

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
}

_, page_name = side_nav(
    modules=MODULES,
    panel_pages=list(PANEL_PAGES),
    default_module="panel",
    default_page="model_compare",
)

page_name = page_name if page_name in PANEL_PAGES else "risk_management"

# Mount every view into the same replaceable host. Clearing the host before a
# slow API call starts prevents the previous page's remaining elements from
# lingering underneath the new page's loading state.
page_host = st.empty()
page_host.empty()
with page_host.container():
    if page_name == "risk_management":
        risk_management.render()
    else:
        PANEL_PAGES[page_name]()
