"""Top horizontal navigation — Linear / Vercel style."""
from __future__ import annotations

from typing import Mapping, Optional, Sequence

import streamlit as st

from frontend.i18n import LANGUAGE_LABELS, tr
from frontend.ui.icons import lucide


_MODULE_LABELS = {
    "panel": ("投研面板", "Research Panel"),
    "game": ("行情侦探社", "Market Detective"),
}

_PAGE_LABELS = {
    "market_overview": ("市场概览", "Market Overview"),
    "daily_alpha": ("每日 Alpha 推荐", "Daily Stock Recommendations"),
    "model_compare": ("模型对比", "Model Arena"),
    "risk_management": ("组合风险管理", "Portfolio Risk Check"),
}


def _label(labels: Mapping[str, tuple[str, str]], value: str) -> str:
    zh, en = labels.get(value, (value, value))
    return tr(zh, en)


def top_nav(
    *,
    modules: Sequence[str],
    panel_pages: Sequence[str],
    default_module: str = "panel",
    default_page: str = "risk_management",
) -> tuple[str, Optional[str]]:
    """Render brand + horizontal workspace / view controls.

    Returns (module_label, page_name_or_None).
    """
    st.session_state.setdefault("_fs_language", "zh")
    st.session_state.setdefault("_fs_module", default_module)
    if st.session_state["_fs_module"] not in modules:
        st.session_state["_fs_module"] = default_module
    st.session_state.setdefault("_fs_page", default_page)

    st.markdown(
        f"""
        <div class="fs-topbar">
          <div class="fs-topbar__brand">
            <div class="fs-topbar__mark">{lucide("activity", 16, "#ffffff")}</div>
            <div class="fs-topbar__titles">
              <span class="fs-topbar__name">FinSight</span>
              <span class="fs-topbar__tag">Research</span>
            </div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    c_label, c_mods, c_live, c_lang = st.columns(
        [1.1, 5.2, 1.0, 1.4], vertical_alignment="center"
    )
    with c_label:
        st.markdown(
            f'<div class="fs-topbar__slot-label">{tr("工作区", "Workspace")}</div>',
            unsafe_allow_html=True,
        )
    with c_mods:
        module = st.segmented_control(
            tr("模块", "Module"),
            options=list(modules),
            default=(
                st.session_state["_fs_module"]
                if st.session_state["_fs_module"] in modules
                else default_module
            ),
            key="fs_module_seg",
            format_func=lambda value: _label(_MODULE_LABELS, value),
            label_visibility="collapsed",
            width="stretch",
        )
        if not module:
            module = st.session_state["_fs_module"]
        st.session_state["_fs_module"] = module
    with c_live:
        st.markdown(
            '<div class="fs-topbar__live">'
            '<span class="fs-status-chip__dot"></span>LIVE</div>',
            unsafe_allow_html=True,
        )
    with c_lang:
        st.segmented_control(
            tr("语言", "Language"),
            options=list(LANGUAGE_LABELS),
            key="_fs_language",
            format_func=lambda value: LANGUAGE_LABELS[value],
            label_visibility="collapsed",
            width="stretch",
        )

    page: Optional[str] = None

    if module == "panel":
        st.markdown('<div class="fs-topbar__divider"></div>', unsafe_allow_html=True)

        r_label, r_views = st.columns([1.1, 7.4], vertical_alignment="center")
        with r_label:
            st.markdown(
                f'<div class="fs-topbar__slot-label">{tr("功能", "View")}</div>',
                unsafe_allow_html=True,
            )
        pages = list(panel_pages)
        with r_views:
            if st.session_state["_fs_page"] in pages:
                page_default = st.session_state["_fs_page"]
            elif default_page in pages:
                page_default = default_page
            else:
                page_default = pages[0]
            page = st.pills(
                tr("功能", "View"),
                options=pages,
                default=page_default,
                key="fs_page_pills",
                format_func=lambda value: _label(_PAGE_LABELS, value),
                label_visibility="collapsed",
            )
            if not page:
                page = page_default
            st.session_state["_fs_page"] = page

    st.markdown('<div class="fs-topbar__rule"></div>', unsafe_allow_html=True)
    return module, page
