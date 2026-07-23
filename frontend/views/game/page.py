"""Module 2: Market Detective Society (static PVP game hosted by FastAPI)."""
from __future__ import annotations

import urllib.error
import urllib.request

import streamlit as st
import streamlit.components.v1 as components

from frontend.api_client import API_BASE
from frontend.ui import page_header

DETECTIVE_PATH = "/static/market_detective/"
DETECTIVE_URL = f"{API_BASE.rstrip('/')}{DETECTIVE_PATH}"


def _api_reachable(timeout_s: float = 1.2) -> bool:
    try:
        with urllib.request.urlopen(DETECTIVE_URL, timeout=timeout_s) as resp:
            return 200 <= resp.status < 500
    except (urllib.error.URLError, TimeoutError, ConnectionError):
        return False


def render() -> None:
    page_header(
        "Market Detective Society",
        "Same-screen chart duel — 6 rounds, return 65% + hits 25% + duels 10%. "
        "UI defaults to English; switch EN / 中文 inside the game.",
        eyebrow="Game · Market Detective",
        icon="gamepad-2",
        status="LIVE",
    )

    if not _api_reachable():
        st.error(
            "Backend is not ready. From the repo root run "
            "`python scripts/start.py` (or "
            "`uvicorn backend.main:app --port 8000`)."
        )
        st.code(DETECTIVE_URL, language=None)
        return

    st.link_button("Open full-screen duel", DETECTIVE_URL, type="primary")
    st.caption(f"Game URL: {DETECTIVE_URL}")
    components.iframe(DETECTIVE_URL, height=920, scrolling=True)
