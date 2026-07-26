"""Reusable Streamlit UI building blocks — presentation only."""
from __future__ import annotations

from pathlib import Path
from typing import Iterable, Literal, Optional, Sequence

import streamlit as st

from frontend.ui.icons import lucide
from frontend.ui.brand import finsight_mark, finsight_wordmark
from frontend.ui.icons import lucide_data_uri

_CSS_PATH = Path(__file__).resolve().parent.parent / "styles" / "terminal.css"

# Light premium finance palette (streamlit-finance-ui)
PLOTLY_COLORS = {
    "bg": "#FFFFFF",
    "paper": "#FFFFFF",
    "grid": "#E5E7EB",
    "text": "#64748B",
    "ink": "#0F172A",
    "primary": "#2563EB",
    "amber": "#2563EB",  # legacy key → primary accent
    # China-market convention: red = up, green = down.  ``bid`` and ``ask``
    # remain semantic UI/risk colours for legacy non-market components.
    "up": "#DC2626",
    "down": "#16A34A",
    "bid": "#16A34A",
    "ask": "#DC2626",
    "signal": "#2563EB",
    "line": "#2563EB",
}

PLOTLY_CONFIG = {
    "displayModeBar": False,
    "responsive": True,
}


def apply_theme() -> None:
    """Inject global CSS (Streamlit remounts each run)."""
    css = _CSS_PATH.read_text(encoding="utf-8") if _CSS_PATH.exists() else ""
    st.html(f"<style>{css}</style>")


def sidebar_brand() -> None:
    st.markdown(
        f"""
        <div class="fs-brand">
          <div class="fs-brand__mark">{finsight_mark(34)}</div>
          <div class="fs-brand__text">
            <div class="fs-brand__name">{finsight_wordmark()}</div>
            <div class="fs-brand__tag">Research</div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def nav_label(text: str) -> None:
    st.markdown(f'<div class="fs-nav-label">{text}</div>', unsafe_allow_html=True)


def status_chip(text: str = "LIVE FEED") -> str:
    return (
        f'<span class="fs-status-chip">'
        f'<span class="fs-status-chip__dot"></span>{text}</span>'
    )


def page_header(
    title: str,
    subtitle: str = "",
    *,
    eyebrow: str = "FinSight",
    icon: str = "layout-dashboard",
    status: Optional[str] = "SYSTEM READY",
) -> None:
    right = status_chip(status) if status else ""
    sub = f'<p class="fs-page-header__sub">{subtitle}</p>' if subtitle else ""
    # Streamlit 1.5x+ 会把 markdown 里的自定义 HTML 当纯文本；用 st.html 渲染。
    st.html(
        f"""
        <div class="fs-page-header">
          <div class="fs-page-header__left">
            <div class="fs-page-header__icon"><img src="{lucide_data_uri(icon)}" alt="" /></div>
            <div>
              <p class="fs-page-header__eyebrow">{eyebrow}</p>
              <h1 class="fs-page-header__title">{title}</h1>
              {sub}
            </div>
          </div>
          {right}
        </div>
        """
    )


def section_title(title: str, hint: str = "") -> None:
    hint_html = f'<span class="fs-section__hint">{hint}</span>' if hint else ""
    st.markdown(
        f"""
        <div class="fs-section">
          <h3 class="fs-section__title">{title}</h3>
          {hint_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def _tooltip_attr(text: str) -> str:
    """转义为可安全放进 HTML title 属性的字符串（原生浏览器悬浮提示）。"""
    return (text.replace("&", "&amp;").replace('"', "&quot;")
                .replace("<", "&lt;").replace(">", "&gt;"))


def metric_card(
    label: str,
    value: str,
    *,
    delta: str = "",
    delta_tone: Literal["", "up", "down"] = "",
    icon: str = "activity",
    tone: Literal["", "bid", "ask", "signal"] = "",
    help: str = "",
) -> str:
    tone_cls = f" fs-metric--{tone}" if tone else ""
    delta_cls = f" fs-metric__delta--{delta_tone}" if delta_tone else ""
    delta_html = (
        f'<div class="fs-metric__delta{delta_cls}">{delta}</div>' if delta else ""
    )
    help_html = (
        f'<span class="fs-metric__help" title="{_tooltip_attr(help)}">'
        f'{lucide("help-circle", 13)}</span>'
        if help else ""
    )
    return (
        f'<div class="fs-metric{tone_cls}">'
        f'<div class="fs-metric__top">'
        f'<span class="fs-metric__label">{label}{help_html}</span>'
        f'<span class="fs-metric__icon">{lucide(icon, 14)}</span>'
        f"</div>"
        f'<div class="fs-metric__value">{value}</div>'
        f"{delta_html}"
        f"</div>"
    )


def metric_grid(cards: Sequence[dict], *, columns: Optional[int] = None) -> None:
    """Render a responsive metric card grid.

    Each card dict: label, value, optional delta / delta_tone / icon / tone.
    """
    n = columns or min(max(len(cards), 1), 5)
    if n == 5:
        grid_cls = "fs-metric-grid fs-metric-grid--5"
    elif n == 3:
        grid_cls = "fs-metric-grid fs-metric-grid--3"
    elif n == 2:
        grid_cls = "fs-metric-grid fs-metric-grid--2"
    else:
        grid_cls = "fs-metric-grid"
    html = [f'<div class="{grid_cls}">']
    for c in cards:
        html.append(
            metric_card(
                c["label"],
                c["value"],
                delta=c.get("delta", ""),
                delta_tone=c.get("delta_tone", ""),
                icon=c.get("icon", "activity"),
                tone=c.get("tone", ""),
                help=c.get("help", ""),
            )
        )
    html.append("</div>")
    st.markdown("".join(html), unsafe_allow_html=True)


def ticker_bar(items: Iterable[tuple[str, str]]) -> None:
    parts = []
    for i, (k, v) in enumerate(items):
        if i:
            parts.append('<span class="sep">·</span>')
        parts.append(f"{k} <strong>{v}</strong>")
    st.markdown(f'<div class="fs-ticker">{"".join(parts)}</div>', unsafe_allow_html=True)


def alert_row(
    message: str,
    *,
    level: Literal["ok", "warn", "danger", "info"] = "warn",
    icon: Optional[str] = None,
) -> None:
    icons = {"ok": "circle-check", "warn": "circle-alert", "danger": "shield-alert",
             "info": "help-circle"}
    ic = icon or icons[level]
    st.markdown(
        f"""
        <div class="fs-alert fs-alert--{level}">
          <span class="fs-alert__icon">{lucide(ic, 16)}</span>
          <div>{message}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def empty_state(title: str, body: str, *, icon: str = "sparkles") -> None:
    st.markdown(
        f"""
        <div class="fs-empty">
          {lucide(icon, 28, "#2563EB")}
          <p class="fs-empty__title">{title}</p>
          <p class="fs-empty__body">{body}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def plotly_layout(**overrides) -> dict:
    """Shared Plotly layout — white, clean, unified hover."""
    base = dict(
        paper_bgcolor=PLOTLY_COLORS["paper"],
        plot_bgcolor=PLOTLY_COLORS["bg"],
        font=dict(family="Inter, sans-serif", color=PLOTLY_COLORS["text"], size=12),
        title=dict(
            font=dict(
                family="Inter, sans-serif",
                color=PLOTLY_COLORS["ink"],
                size=14,
            )
        ),
        margin=dict(t=48, b=36, l=48, r=24),
        hovermode="x unified",
        xaxis=dict(
            gridcolor=PLOTLY_COLORS["grid"],
            zerolinecolor=PLOTLY_COLORS["grid"],
            linecolor=PLOTLY_COLORS["grid"],
            tickfont=dict(family="Inter, sans-serif", size=11),
        ),
        yaxis=dict(
            gridcolor=PLOTLY_COLORS["grid"],
            zerolinecolor=PLOTLY_COLORS["grid"],
            linecolor=PLOTLY_COLORS["grid"],
            tickfont=dict(family="Inter, sans-serif", size=11),
        ),
        legend=dict(
            bgcolor="rgba(255,255,255,0)",
            borderwidth=0,
            font=dict(color=PLOTLY_COLORS["text"], size=12),
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="left",
            x=0,
        ),
        colorway=[
            PLOTLY_COLORS["primary"],
            PLOTLY_COLORS["bid"],
            PLOTLY_COLORS["ask"],
            "#0EA5E9",
            "#8B5CF6",
            "#F59E0B",
        ],
        hoverlabel=dict(
            bgcolor="#FFFFFF",
            bordercolor=PLOTLY_COLORS["grid"],
            font=dict(family="Inter, sans-serif", color=PLOTLY_COLORS["ink"], size=12),
        ),
    )
    base.update(overrides)
    return base


def show_plotly(fig, **kwargs) -> None:
    """Render Plotly with project defaults (no toolbar, responsive)."""
    st.plotly_chart(
        fig,
        width="stretch",
        config=PLOTLY_CONFIG,
        **kwargs,
    )
