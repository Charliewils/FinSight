"""模块二：行情侦探社（静态 PVP 读图游戏，由 FastAPI 托管）。"""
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
        "行情侦探社",
        "双人同屏读图对决，6 回合历史行情切片，账户表现 65% + 猜中 25% + 交锋 10%。",
        eyebrow="Game · Market Detective",
        icon="gamepad-2",
        status="LIVE",
    )

    if not _api_reachable():
        st.error(
            "后端未就绪，无法加载对局页。请在仓库根目录运行："
            "`python scripts/start.py`（或单独启动 "
            "`uvicorn backend.main:app --reload --port 8000`）。"
        )
        st.code(DETECTIVE_URL, language=None)
        return

    st.link_button("全屏打开对局", DETECTIVE_URL, type="primary")
    st.caption(f"对局页：{DETECTIVE_URL}")
    components.iframe(DETECTIVE_URL, height=920, scrolling=True)
