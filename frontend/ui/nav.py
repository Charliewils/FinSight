"""Top horizontal navigation — Linear / Vercel style."""
from __future__ import annotations

from typing import Mapping, Optional, Sequence

import streamlit as st

from frontend.ui.icons import lucide


def top_nav(
    *,
    modules: Sequence[str],
    panel_pages_by_role: Mapping[str, Sequence[str]],
    default_module: str = "投研面板",
    default_page: str = "组合风险管理",
) -> tuple[str, Optional[str], Optional[str]]:
    """Render brand + horizontal workspace / role / view controls.

    Returns (module_label, role_or_None, page_name_or_None).
    """
    st.session_state.setdefault("_fs_module", default_module)
    st.session_state.setdefault("_fs_role", "投资者")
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

    c_label, c_mods, c_live = st.columns([1.1, 6.2, 1.2], vertical_alignment="center")
    with c_label:
        st.markdown(
            '<div class="fs-topbar__slot-label">Workspace</div>',
            unsafe_allow_html=True,
        )
    with c_mods:
        module = st.segmented_control(
            "模块",
            options=list(modules),
            default=(
                st.session_state["_fs_module"]
                if st.session_state["_fs_module"] in modules
                else default_module
            ),
            key="fs_module_seg",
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

    role: Optional[str] = None
    page: Optional[str] = None

    if module == "投研面板":
        st.markdown('<div class="fs-topbar__divider"></div>', unsafe_allow_html=True)

        r_label, r_role, r_views = st.columns(
            [1.1, 2.4, 5.0], vertical_alignment="center"
        )
        with r_label:
            st.markdown(
                '<div class="fs-topbar__slot-label">Desk</div>',
                unsafe_allow_html=True,
            )
        with r_role:
            role = st.segmented_control(
                "角色",
                options=list(panel_pages_by_role.keys()),
                default=st.session_state["_fs_role"],
                key="fs_role_seg",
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
                "功能",
                options=pages,
                default=page_default,
                key=f"fs_page_pills_{role}",
                label_visibility="collapsed",
            )
            if not page:
                page = page_default
            st.session_state["_fs_page"] = page

    st.markdown('<div class="fs-topbar__rule"></div>', unsafe_allow_html=True)
    return module, role, page
