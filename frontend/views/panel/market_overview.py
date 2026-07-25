"""Premium one-screen A-share market radar."""
from __future__ import annotations

from datetime import datetime
from html import escape
from urllib.parse import urlparse

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from frontend.api_client import get
from frontend.i18n import is_english, market_label, tr
from frontend.ui import (
    alert_row,
    empty_state,
    page_header,
    plotly_layout,
    section_title,
    show_plotly,
    ticker_bar,
)
from frontend.ui.components import PLOTLY_COLORS
from frontend.ui.icons import lucide

_STATUS_LABELS = {
    "pre_open": ("集合竞价", "PRE-OPEN"),
    "trading": ("交易中", "LIVE"),
    "lunch_break": ("午间休市", "MIDDAY BREAK"),
    "closed": ("已收盘", "CLOSED"),
}

_BAND_LABELS = {
    "leading": ("领涨", "Leading"),
    "steady": ("震荡", "Steady"),
    "lagging": ("承压", "Lagging"),
}


def _render_html(markup: str) -> None:
    """Render sibling HTML nodes without Markdown treating indentation as code."""
    compact = "".join(line.strip() for line in markup.splitlines())
    st.markdown(compact, unsafe_allow_html=True)


def _loading_shell() -> None:
    """Paint a stable market-radar skeleton before the API call completes."""
    cards = "".join(
        '<span class="mo-loading__card"><i></i><b></b><em></em></span>'
        for _ in range(5)
    )
    _render_html(
        f"""
        <section class="mo-loading" role="status" aria-live="polite" aria-busy="true">
          <div class="mo-loading__head">
            <span class="mo-loading__radar">{lucide("radar", 22)}</span>
            <span>
              <strong>{tr("正在扫描当前市场", "Scanning the current market")}</strong>
              <small>{tr("同步指数、行业温度与实时要闻", "Syncing indices, sectors, and live news")}</small>
            </span>
            <i class="mo-loading__pulse"></i>
          </div>
          <div class="mo-loading__cards">{cards}</div>
          <div class="mo-loading__panels"><span></span><span></span></div>
        </section>
        """
    )


def _safe_url(value: object) -> str:
    url = str(value or "").strip()
    parsed = urlparse(url)
    return url if parsed.scheme in {"http", "https"} and parsed.netloc else ""


def _format_amount(value: object) -> str:
    try:
        amount = float(value or 0)
    except (TypeError, ValueError):
        return "—"
    if not amount:
        return "—"
    if is_english():
        if abs(amount) >= 1_000_000_000_000:
            return f"{amount / 1_000_000_000_000:.2f}T"
        if abs(amount) >= 1_000_000_000:
            return f"{amount / 1_000_000_000:.1f}B"
        if abs(amount) >= 1_000_000:
            return f"{amount / 1_000_000:.1f}M"
        if abs(amount) >= 1_000:
            return f"{amount / 1_000:.1f}K"
    elif abs(amount) >= 1_000_000_000_000:
        return f"{amount / 1_000_000_000_000:.2f}万亿"
    elif abs(amount) >= 100_000_000:
        return f"{amount / 100_000_000:.1f}亿"
    elif abs(amount) >= 10_000:
        return f"{amount / 10_000:.1f}万"
    return f"{amount:,.0f}"


def _format_as_of(value: object) -> str:
    text = str(value or "")
    try:
        dt = datetime.fromisoformat(text)
        return dt.strftime("%b %d, %H:%M:%S") if is_english() else dt.strftime("%m月%d日 %H:%M:%S")
    except ValueError:
        return text or "—"


def _index_tape(indices: list[dict]) -> None:
    cards = []
    for item in indices:
        change = float(item.get("change_pct") or 0)
        tone = "up" if change >= 0 else "down"
        cards.append(
            f"""
            <div class="mo-index-card mo-index-card--{tone}">
              <div class="mo-index-card__top">
                <span>{escape(market_label(item.get("name") or "—"))}</span>
                <span class="mo-index-card__code">{escape(str(item.get("code") or ""))}</span>
              </div>
              <div class="mo-index-card__value">{float(item.get("value") or 0):,.2f}</div>
              <div class="mo-index-card__foot">
                <span class="mo-index-card__delta">{change:+.2f}%</span>
                <span>{tr("成交额", "Turnover")} {_format_amount(item.get("amount"))}</span>
              </div>
            </div>
            """
        )
    _render_html(
        f'<div class="mo-index-tape">{"".join(cards)}</div>',
    )


def _pulse_panel(data: dict) -> None:
    breadth = data.get("breadth") or {}
    sentiment = int(data.get("sentiment_index") or 50)
    if sentiment >= 65:
        signal_zh, signal_en = "偏强", "Risk-on"
    elif sentiment <= 35:
        signal_zh, signal_en = "谨慎", "Defensive"
    else:
        signal_zh, signal_en = "均衡", "Balanced"
    up_ratio = float(breadth.get("up_ratio") or 0)
    leading = int(breadth.get("leading_sectors") or 0)
    lagging = int(breadth.get("lagging_sectors") or 0)
    _render_html(
        f"""
        <div class="mo-pulse">
          <div class="mo-pulse__score">
            <span class="mo-pulse__eyebrow">{tr("市场温度", "Market pulse")}</span>
            <strong>{sentiment}</strong><span>/100</span>
            <small>{tr(signal_zh, signal_en)}</small>
          </div>
          <div class="mo-pulse__meter" role="progressbar"
               aria-label="{tr("市场温度", "Market pulse")}"
               aria-valuemin="0" aria-valuemax="100" aria-valuenow="{sentiment}">
            <span style="width:{max(0, min(100, sentiment))}%"></span>
          </div>
          <div class="mo-pulse__stats">
            <div><span>{tr("上涨占比", "Advance ratio")}</span><strong>{up_ratio:.1f}%</strong></div>
            <div><span>{tr("领涨行业", "Leading")}</span><strong>{leading}</strong></div>
            <div><span>{tr("承压行业", "Lagging")}</span><strong>{lagging}</strong></div>
          </div>
        </div>
        """,
    )


def _sector_treemap(sectors: list[dict]) -> None:
    frame = pd.DataFrame(sectors).copy()
    if len(frame) > 72:
        # Keep the map legible; the sortable table below still contains every row.
        frame = frame.nlargest(72, "market_cap")
    frame["size"] = pd.to_numeric(frame["market_cap"], errors="coerce").fillna(0)
    if not frame["size"].gt(0).any():
        frame["size"] = 1
    else:
        floor = frame.loc[frame["size"].gt(0), "size"].quantile(0.15)
        frame["size"] = frame["size"].clip(lower=max(floor, 1))
    frame["涨跌幅"] = pd.to_numeric(frame["change_pct"], errors="coerce").fillna(0)
    frame["行业"] = frame["sector"].map(market_label)
    frame["上涨家数"] = frame["advancers"]
    frame["下跌家数"] = frame["decliners"]
    frame["净流入"] = frame["net_inflow"].map(_format_amount)
    changes = frame["涨跌幅"].tolist()
    color_bound = max([abs(value) for value in changes] + [0.1])
    hover = (
            "<b>%{label}</b><br>"
            f"{tr('涨跌幅', 'Change')}: %{{customdata[0]:+.2f}}%<br>"
            f"{tr('上涨 / 下跌', 'Advancers / decliners')}: "
            "%{customdata[1]} / %{customdata[2]}<br>"
            f"{tr('主力净流入', 'Net inflow')}: %{{customdata[3]}}<extra></extra>"
    )
    custom_rows = frame[["涨跌幅", "上涨家数", "下跌家数", "净流入"]].values.tolist()
    fig = go.Figure(
        go.Treemap(
            ids=["market-root"] + [f"sector-{index}" for index in frame.index],
            labels=[""] + frame["行业"].astype(str).tolist(),
            parents=[""] + ["market-root"] * len(frame),
            values=[float(frame["size"].sum())] + frame["size"].astype(float).tolist(),
            branchvalues="total",
            customdata=[[0, 0, 0, "—"]] + custom_rows,
            text=[""] + [
                f"<b>{escape(str(name))}</b><br>{change:+.2f}%"
                for name, change in zip(frame["行业"], changes)
            ],
            texttemplate="%{text}",
            hovertemplate=["<extra></extra>"] + [hover] * len(frame),
            marker=dict(
                colors=[0] + changes,
                colorscale=[
                    [0.0, PLOTLY_COLORS["down"]],
                    [0.42, "#DCFCE7"],
                    [0.5, "#F8FAFC"],
                    [0.58, "#FEE2E2"],
                    [1.0, PLOTLY_COLORS["up"]],
                ],
                cmin=-color_bound,
                cmax=color_bound,
                cmid=0,
                colorbar=dict(
                    title=tr("涨跌 %", "Change %"),
                    thickness=10,
                    len=0.72,
                    tickfont=dict(size=10),
                ),
                line=dict(width=2, color="#FFFFFF"),
            ),
            root=dict(color="#FFFFFF"),
            pathbar=dict(visible=False),
        )
    )
    fig.update_traces(
        textfont=dict(family="Inter, sans-serif", size=13),
    )
    layout = plotly_layout(height=510)
    layout.update(
        title=dict(text=""),
        margin=dict(t=8, b=8, l=8, r=8),
    )
    fig.update_layout(**layout)
    show_plotly(fig)


def _sector_rank_item(item: dict, rank: int) -> str:
    change = float(item.get("change_pct") or 0)
    tone = "up" if change >= 0 else "down"
    width = min(100, max(7, abs(change) / 4 * 100))
    leader = escape(str(item.get("leader") or "—"))
    return f"""
      <div class="mo-sector-row">
        <span class="mo-sector-row__rank">{rank:02d}</span>
        <div class="mo-sector-row__main">
          <div class="mo-sector-row__line">
          <strong>{escape(market_label(item.get("sector") or "—"))}</strong>
            <span class="mo-sector-row__delta mo-sector-row__delta--{tone}">{change:+.2f}%</span>
          </div>
          <div class="mo-sector-row__bar"><span class="mo-sector-row__bar--{tone}" style="width:{width:.0f}%"></span></div>
          <div class="mo-sector-row__meta">
            <span>{tr("领涨", "Leader")} {leader}</span>
            <span>{item.get("advancers", 0)} ↑ / {item.get("decliners", 0)} ↓</span>
          </div>
        </div>
      </div>
    """


def _sector_bands(sectors: list[dict]) -> None:
    columns = st.columns(3, gap="large")
    configs = (
        ("leading", "trending-up"),
        ("steady", "activity"),
        ("lagging", "shield-alert"),
    )
    for column, (band, icon) in zip(columns, configs):
        items = [item for item in sectors if item.get("band") == band]
        if band == "lagging":
            items = sorted(items, key=lambda x: x.get("change_pct", 0))
        else:
            items = sorted(
                items, key=lambda x: x.get("change_pct", 0), reverse=True
            )
        label = tr(*_BAND_LABELS[band])
        with column:
            _render_html(
                f"""
                <div class="mo-band-head mo-band-head--{band}">
                  <span>{lucide(icon, 15)}</span>
                  <strong>{label}</strong>
                  <small>{len(items)} {tr("个行业", "sectors")}</small>
                </div>
                <div class="mo-sector-list">
                  {"".join(_sector_rank_item(item, i + 1) for i, item in enumerate(items[:6]))}
                </div>
                """,
            )


def _news_feed(news: list[dict]) -> None:
    items = []
    for index, item in enumerate(news[:8]):
        title = escape(str(item.get("title") or "—"))
        source = escape(market_label(item.get("source") or tr("财经资讯", "Finance")))
        published = escape(str(item.get("published_at") or ""))
        category = escape(market_label(item.get("category") or tr("财经", "Finance")))
        url = _safe_url(item.get("url"))
        title_html = (
            f'<a href="{escape(url, quote=True)}" target="_blank" rel="noopener noreferrer">{title}</a>'
            if url else f"<span>{title}</span>"
        )
        items.append(
            f"""
            <article class="mo-news-item">
              <div class="mo-news-item__rail">
                <span>{index + 1:02d}</span><i></i>
              </div>
              <div class="mo-news-item__body">
                <div class="mo-news-item__meta">
                  <span>{category}</span><time>{published}</time>
                </div>
                <h4>{title_html}</h4>
                <small>{source}</small>
              </div>
            </article>
            """
        )
    _render_html(
        f'<div class="mo-news-feed">{"".join(items)}</div>',
    )


def _detail_table(sectors: list[dict]) -> None:
    frame = pd.DataFrame(sectors)
    if frame.empty:
        return
    frame["分类"] = frame["band"].map(
        lambda value: tr(*_BAND_LABELS.get(value, _BAND_LABELS["steady"]))
    )
    frame["行业"] = frame["sector"].map(market_label)
    frame["涨跌幅"] = frame["change_pct"]
    frame["换手率"] = frame["turnover_rate"]
    frame["主力净流入"] = frame["net_inflow"]
    frame["上涨 / 下跌"] = (
        frame["advancers"].astype(str) + " / " + frame["decliners"].astype(str)
    )
    frame["领涨股"] = frame["leader"].map(market_label)
    labels = {
        "行业": tr("行业", "Sector"),
        "分类": tr("分类", "Band"),
        "涨跌幅": tr("涨跌幅", "Change"),
        "换手率": tr("换手率", "Turnover"),
        "主力净流入": tr("主力净流入", "Net inflow"),
        "上涨 / 下跌": tr("上涨 / 下跌", "Advancers / decliners"),
        "领涨股": tr("领涨股", "Leading stock"),
    }
    view = frame[list(labels)].rename(columns=labels)
    st.dataframe(
        view,
        hide_index=True,
        width="stretch",
        height=430,
        column_config={
            labels["涨跌幅"]: st.column_config.NumberColumn(
                labels["涨跌幅"], format="%+.2f%%"
            ),
            labels["换手率"]: st.column_config.NumberColumn(
                labels["换手率"], format="%.2f%%"
            ),
            labels["主力净流入"]: st.column_config.NumberColumn(
                labels["主力净流入"], format="%.0f"
            ),
        },
    )


def render() -> None:
    page_header(
        tr("市场概览", "Market Overview"),
        tr("读懂今天：指数定方向，行业看结构，新闻找催化。",
           "Read the session through direction, rotation, and catalysts."),
        eyebrow=tr("Panel · A股雷达", "Panel · A-share radar"),
        icon="radar",
        status=tr("市场雷达", "MARKET RADAR"),
    )

    loading_slot = st.empty()
    with loading_slot.container():
        _loading_shell()

    try:
        data = get("/market/overview", timeout=35)
    except Exception as exc:
        loading_slot.empty()
        empty_state(
            tr("市场数据暂时不可用", "Market data unavailable"),
            tr(f"请确认后端已启动：{exc}", f"Make sure the API is running: {exc}"),
            icon="circle-alert",
        )
        return

    loading_slot.empty()
    status_key = str(data.get("market_status") or "closed")
    status = tr(*_STATUS_LABELS.get(status_key, _STATUS_LABELS["closed"]))
    ticker_bar([
        (tr("市场状态", "STATUS"), status),
        (tr("数据时间", "AS OF"), _format_as_of(data.get("as_of"))),
    ])

    if data.get("is_fallback"):
        alert_row(
            tr(
                "部分公开数据源暂时不可达；相关区域已切换为降级快照，恢复后会自动更新。",
                "Some public feeds are unavailable; affected areas use a fallback snapshot.",
            ),
            level="warn",
            icon="circle-alert",
        )

    _index_tape(data.get("indices") or [])
    _pulse_panel(data)

    sectors = data.get("sector_rotation") or []
    news = data.get("news") or []
    left, right = st.columns([1.75, 1], gap="large")
    with left:
        section_title(
            tr("行业温度图", "Sector temperature map"),
            tr(
                f"市值前 {min(72, len(sectors))} / 全部 {len(sectors)} 个行业",
                f"Top {min(72, len(sectors))} by cap / {len(sectors)} total",
            ),
        )
        _sector_treemap(sectors)
    with right:
        section_title(
            tr("实时市场要闻", "Live market news"),
            tr("最新优先", "LATEST FIRST"),
        )
        _news_feed(news)

    section_title(
        tr("行业强弱分层", "Sector strength bands"),
        tr("阈值：±0.50%", "THRESHOLD ±0.50%"),
    )
    _sector_bands(sectors)

    section_title(
        tr("全部行业明细", "All sector details"),
        tr("支持排序", "SORTABLE"),
    )
    _detail_table(sectors)
    st.caption(
        tr(
            f"数据源：{data.get('source', '公开市场数据')} · "
            "行情约每 60 秒刷新 · 仅供研究展示，不构成投资建议",
            f"Source: {market_label(data.get('source', 'public market data'))} · "
            "Quotes refresh about every 60 seconds · For research only",
        )
    )
