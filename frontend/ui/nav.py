"""Persistent left navigation for the FinSight workspace."""
from __future__ import annotations

from html import escape
from typing import Mapping, Optional, Sequence

import streamlit as st

from frontend.api_client import DETECTIVE_URL
from frontend.i18n import LANGUAGE_LABELS, tr
from frontend.ui.brand import finsight_mark, finsight_wordmark
from frontend.ui.icons import lucide


_MODULE_LABELS = {
    "panel": ("投研面板", "Research Panel"),
    "game": ("行情侦探社", "Market Detective"),
}

_PAGE_LABELS = {
    "market_overview": ("市场概览", "Market Overview"),
    "daily_alpha": ("每日股票推荐", "Daily Stock Recommendations"),
    "model_compare": ("模型对比", "Model Arena"),
    "risk_management": ("组合风险管理", "Portfolio Risk Check"),
    "ai_analyst": ("智能投资助手", "Your Stock Advisor"),
}

_PAGE_ICONS = {
    "market_overview": ":material/monitoring:",
    "daily_alpha": ":material/auto_awesome:",
    "model_compare": ":material/model_training:",
    "risk_management": ":material/shield:",
}

def _label(labels: Mapping[str, tuple[str, str]], value: str) -> str:
    zh, en = labels.get(value, (value, value))
    return tr(zh, en)


def _section_label(zh: str, en: str) -> None:
    st.markdown(
        f'<div class="fs-sidebar__section-label">{tr(zh, en)}</div>',
        unsafe_allow_html=True,
    )


def _open_panel(page_name: str) -> None:
    """Apply navigation state before Streamlit redraws the selected page."""
    if st.session_state.get("_fs_page") != page_name:
        # The first rerun is intentionally a lightweight transition run.  It
        # lets Streamlit retire every stale element from the previous page
        # before the destination starts a potentially slow API request.
        st.session_state["_fs_page_transition"] = page_name
    st.session_state["_fs_module"] = "panel"
    st.session_state["_fs_page"] = page_name


def side_nav(
    *,
    modules: Sequence[str],
    panel_pages: Sequence[str],
    default_module: str = "panel",
    default_page: str = "risk_management",
) -> tuple[str, Optional[str]]:
    """Render the brand, research views, game app, and locale in the sidebar."""
    st.session_state.setdefault("_fs_language", "zh")
    st.session_state.setdefault("_fs_module", default_module)
    if st.session_state["_fs_module"] not in modules:
        st.session_state["_fs_module"] = default_module
    # The game now opens its own full-screen URL instead of occupying the
    # Streamlit content area. Normalise sessions created by the old route.
    if st.session_state["_fs_module"] == "game":
        st.session_state["_fs_module"] = default_module

    pages = list(panel_pages)
    fallback_page = default_page if default_page in pages else pages[0]
    st.session_state.setdefault("_fs_page", fallback_page)
    if st.session_state["_fs_page"] not in pages:
        st.session_state["_fs_page"] = fallback_page

    with st.sidebar:
        st.markdown(
            f"""
            <div class="fs-sidebar__brand">
              <div class="fs-sidebar__brand-mark">{finsight_mark(34)}</div>
              <div>
                <div class="fs-sidebar__brand-row">
                  <span class="fs-sidebar__brand-name">{finsight_wordmark()}</span>
                  <span class="fs-sidebar__live"><i></i>LIVE</span>
                </div>
                <div class="fs-sidebar__brand-tag">Research workspace</div>
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        _section_label("投研面板", "Research panel")
        for page_name in pages:
            is_active = (
                st.session_state["_fs_module"] == "panel"
                and st.session_state["_fs_page"] == page_name
            )
            st.button(
                _label(_PAGE_LABELS, page_name),
                key=f"fs_nav_{page_name}",
                icon=_PAGE_ICONS.get(page_name),
                type="primary" if is_active else "secondary",
                width="stretch",
                on_click=_open_panel,
                args=(page_name,),
            )

        st.markdown('<div class="fs-sidebar__divider"></div>', unsafe_allow_html=True)
        _section_label("探索", "Explore")

        game_label = escape(_label(_MODULE_LABELS, "game"))
        game_subtitle = escape(tr("六回合读图对决", "Six-round chart duel"))
        game_action = escape(tr("全屏进入", "OPEN GAME"))
        game_url = escape(DETECTIVE_URL, quote=True)
        st.markdown(
            f"""
            <a class="fs-game-app-link" href="{game_url}" target="_self"
               aria-label="{game_label} · {game_action}" title="{game_action}">
              <span class="fs-game-app-link__icon">{lucide("gamepad-2", 22, "#ffffff")}</span>
              <span class="fs-game-app-link__copy">
                <strong>{game_label}</strong>
                <small>{game_subtitle}</small>
              </span>
              <span class="fs-game-app-link__arrow" aria-hidden="true">↗</span>
            </a>
            """,
            unsafe_allow_html=True,
        )

        st.markdown('<div class="fs-sidebar__footer-spacer"></div>', unsafe_allow_html=True)
        _section_label("语言", "Language")
        st.segmented_control(
            tr("语言", "Language"),
            options=list(LANGUAGE_LABELS),
            key="_fs_language",
            format_func=lambda value: LANGUAGE_LABELS[value],
            label_visibility="collapsed",
            width="stretch",
        )

    module = st.session_state["_fs_module"]
    page: Optional[str] = st.session_state["_fs_page"] if module == "panel" else None
    return module, page


# Compatibility alias for code that imported the previous navigation function.
top_nav = side_nav
