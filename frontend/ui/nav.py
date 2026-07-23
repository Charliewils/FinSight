"""Top horizontal navigation — Linear / Vercel style."""
from __future__ import annotations

from typing import Mapping, Optional, Sequence

import streamlit as st

from frontend.i18n import LANGUAGE_LABELS, tr
from frontend.ui.icons import lucide


_MODULE_LABELS = {
    "panel": ("投研面板", "Research Panel"),
    "game": ("行情侦探社", "Market Detective"),
    "advisor": ("财务顾问", "Financial Advisor"),
}

_ROLE_LABELS = {
    "investor": ("投资者", "Investor"),
    "researcher": ("研究员", "Researcher"),
}

_PAGE_LABELS = {
    "market_overview": ("市场概览", "Market Overview"),
    "daily_alpha": ("每日 Alpha 推荐", "Daily Alpha Picks"),
    "model_lab": ("模型实验室", "Model Lab"),
    "model_registry": ("模型管理/注册", "Model Registry"),
    "risk_management": ("组合风险管理", "Portfolio Risk"),
}


def _label(labels: Mapping[str, tuple[str, str]], value: str) -> str:
    zh, en = labels.get(value, (value, value))
    return tr(zh, en)


def top_nav(
    *,
    modules: Sequence[str],
    panel_pages_by_role: Mapping[str, Sequence[str]],
    default_module: str = "panel",
    default_role: str = "investor",
    default_page: str = "risk_management",
) -> tuple[str, Optional[str], Optional[str]]:
    """Render brand + horizontal workspace / role / view controls.

    Returns (module_label, role_or_None, page_name_or_None).
    """
    st.session_state.setdefault("_fs_language", "zh")
    st.session_state.setdefault("_fs_module", default_module)
    if st.session_state["_fs_module"] not in modules:
        st.session_state["_fs_module"] = default_module
    roles = list(panel_pages_by_role.keys())
    if default_role not in roles:
        raise ValueError(f"default_role 必须属于 {roles}")
    st.session_state.setdefault("_fs_role", default_role)
    if st.session_state["_fs_role"] not in roles:
        st.session_state["_fs_role"] = default_role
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

    role: Optional[str] = None
    page: Optional[str] = None

    if module == "panel":
        st.markdown('<div class="fs-topbar__divider"></div>', unsafe_allow_html=True)

        r_label, r_role, r_views = st.columns(
            [1.1, 2.4, 5.0], vertical_alignment="center"
        )
        with r_label:
            st.markdown(
                f'<div class="fs-topbar__slot-label">{tr("角色", "Desk")}</div>',
                unsafe_allow_html=True,
            )
        with r_role:
            role = st.segmented_control(
                tr("角色", "Role"),
                options=roles,
                default=st.session_state["_fs_role"],
                key="fs_role_seg",
                format_func=lambda value: _label(_ROLE_LABELS, value),
                label_visibility="collapsed",
                width="stretch",
            )
            if not role:
                role = st.session_state["_fs_role"]
            st.session_state["_fs_role"] = role

        pages = list(panel_pages_by_role[role])
        with r_views:
            page_default = (
                st.session_state["_fs_page"]
                if st.session_state["_fs_page"] in pages
                else default_page
            )
            page = st.pills(
                tr("功能", "View"),
                options=pages,
                default=page_default,
                key=f"fs_page_pills_{role}",
                format_func=lambda value: _label(_PAGE_LABELS, value),
                label_visibility="collapsed",
            )
            if not page:
                page = page_default
            st.session_state["_fs_page"] = page

    st.markdown('<div class="fs-topbar__rule"></div>', unsafe_allow_html=True)
    return module, role, page
