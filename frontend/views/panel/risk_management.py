"""组合风险管理页面（任务一，完整实现）。

投资者视图：账户概览、风险评分、核心 VaR/CVaR、告警提示。
研究员视图：另加因子/行业暴露、Shapley 归因、压力测试、告警与指标历史、方法学参数。
"""
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from frontend.api_client import ApiError, get, post, put
from frontend.i18n import tr
from frontend.ui import (
    alert_row,
    empty_state,
    metric_grid,
    page_header,
    plotly_layout,
    section_title,
    show_plotly,
    ticker_bar,
)
from frontend.ui.components import PLOTLY_COLORS

COV_METHOD_LABELS = {
    "ledoit_wolf": ("Ledoit-Wolf 收缩", "Ledoit-Wolf Shrinkage"),
    "sample": ("样本协方差", "Sample Covariance"),
    "ewma": ("EWMA (λ=0.94)", "EWMA (λ=0.94)"),
}


def _cov_label(value: str) -> str:
    zh, en = COV_METHOD_LABELS.get(value, (value, value))
    return tr(zh, en)


def _load_report(cov_method: str):
    return post("/risk/report", json={"cov_method": cov_method})


def _portfolio_editor():
    with st.expander(tr("持仓编辑（股数 + 成本价，权重自动按市值计算）",
                        "Edit holdings (shares + cost; weights use market value)"), expanded=False):
        data = get("/portfolio")
        df = pd.DataFrame(data["holdings"])[
            ["ts_code", "name", "industry", "shares", "cost_price"]]
        edited = st.data_editor(
            df, num_rows="dynamic", hide_index=True,
            column_config={
                "ts_code": st.column_config.TextColumn(tr("代码", "Ticker"), required=True),
                "name": st.column_config.TextColumn(tr("名称", "Name"), disabled=True),
                "industry": st.column_config.TextColumn(tr("行业", "Industry"), disabled=True),
                "shares": st.column_config.NumberColumn(tr("股数", "Shares"), min_value=0, step=100),
                "cost_price": st.column_config.NumberColumn(
                    tr("成本价", "Cost Price"), min_value=0.0, step=0.01, format="%.2f"),
            },
            key="portfolio_editor",
        )
        cash = st.number_input(
            tr("账户现金（元）", "Account Cash (CNY)"), min_value=0.0,
            value=float(data.get("cash", 0.0)), step=10000.0)
        if st.button(tr("保存持仓", "Save Holdings"), type="primary"):
            holdings = [
                {"ts_code": str(r["ts_code"]).strip(),
                 "shares": float(r["shares"]),
                 "cost_price": float(r["cost_price"])}
                for _, r in edited.iterrows()
                if str(r["ts_code"]).strip()
                and float(r["shares"] or 0) > 0 and float(r["cost_price"] or 0) > 0
            ]
            try:
                put("/portfolio", json={"cash": cash, "holdings": holdings})
                st.success(tr("持仓已保存，重新计算风险报告中…",
                              "Holdings saved. Recalculating the risk report…"))
                st.cache_data.clear()
                st.rerun()
            except ApiError as exc:
                st.error(str(exc))


def _risk_score(report: dict) -> int:
    """0-100 风险评分：VaR、回撤、告警数量的简单加权映射，越高越危险。"""
    var95 = report["var_cvar"]["95"]["historical"]["var"]
    mdd = report["summary"]["max_drawdown"]
    n_alerts = len(report["alerts"])
    score = min(100, var95 / 0.05 * 40 + mdd / 0.4 * 40 + min(n_alerts, 5) * 4)
    return int(round(score))


def _render_alerts(report: dict):
    section_title(tr("风险告警", "Risk Alerts"), "RULE ENGINE")
    alerts = report["alerts"]
    if not alerts:
        alert_row(tr("当前无风险告警", "No active risk alerts"), level="ok")
        return
    alert_row(tr(f"共 {len(alerts)} 条风险告警", f"{len(alerts)} risk alerts"), level="danger")
    for a in alerts:
        lvl = {"高": "danger", "中": "warn", "低": "warn"}.get(a["level"], "warn")
        alert_row(f"<strong>[{a['level']}] {a['rule']}</strong>：{a['message']}", level=lvl)


def _render_account(report: dict):
    acc = report["account"]
    pnl = acc["total_unrealized_pnl"]
    section_title(tr("账户概览", "Account"), "NAV DESK")
    metric_grid([
        {"label": tr("账户净值 NAV", "Account NAV"), "value": f"{acc['nav']:,.0f}",
         "delta": "CNY", "icon": "wallet", "tone": "signal"},
        {"label": tr("股票市值", "Stock Value"), "value": f"{acc['stock_value']:,.0f}",
         "delta": "CNY", "icon": "bar-chart-2"},
        {"label": tr("现金", "Cash"), "value": f"{acc['cash']:,.0f}",
         "delta": "CNY", "icon": "briefcase"},
        {"label": tr("浮动盈亏", "Unrealized P&L"), "value": f"{pnl:+,.0f}",
         "delta": tr("未实现", "unrealized"), "icon": "trending-up",
         "tone": "bid" if pnl >= 0 else "ask",
         "delta_tone": "up" if pnl >= 0 else "down"},
    ])


def _render_summary(report: dict):
    s = report["summary"]
    vc = report["var_cvar"]
    va = report["var_amounts"]
    score = _risk_score(report)
    tone = "bid" if score < 40 else ("signal" if score < 70 else "ask")
    section_title(tr("风险快照", "Risk Snapshot"), "VaR · VOL · DRAWDOWN")
    metric_grid([
        {"label": tr("风险评分", "Risk Score"), "value": f"{score}/100",
         "delta": tr("越高越危险", "Higher means riskier"), "icon": "shield-alert", "tone": tone},
        {"label": tr("95% 日 VaR", "95% Daily VaR"), "value": f"{vc['95']['historical']['var']:.2%}",
         "delta": f"-{va['var95_amount']:,.0f} CNY", "icon": "activity", "tone": "ask"},
        {"label": tr("95% 日 CVaR", "95% Daily CVaR"), "value": f"{vc['95']['historical']['cvar']:.2%}",
         "delta": f"-{va['cvar95_amount']:,.0f} CNY", "icon": "radar", "tone": "ask"},
        {"label": tr("年化波动率", "Annualized Volatility"), "value": f"{s['annualized_volatility']:.2%}",
         "icon": "line-chart", "tone": "signal"},
        {"label": tr("最大回撤", "Max Drawdown"), "value": f"{s['max_drawdown']:.2%}",
         "icon": "trending-up", "tone": "ask"},
    ], columns=5)


def _render_var_table(report: dict):
    vc = report["var_cvar"]
    method_names = {
        "parametric": tr("参数法（正态）", "Parametric (Normal)"),
        "historical": tr("历史模拟法", "Historical Simulation"),
        "monte_carlo": tr("蒙特卡洛法", "Monte Carlo"),
    }
    rows = []
    for m_key, m_name in method_names.items():
        rows.append({
            tr("方法", "Method"): m_name,
            "95% VaR": f"{vc['95'][m_key]['var']:.2%}",
            "95% CVaR": f"{vc['95'][m_key]['cvar']:.2%}",
            "99% VaR": f"{vc['99'][m_key]['var']:.2%}",
            "99% CVaR": f"{vc['99'][m_key]['cvar']:.2%}",
        })
    st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True)
    st.caption(tr("比例口径为占股票市值；顶部指标卡同时给出金额口径（历史法）。",
                  "Percentages are relative to stock value; the cards above also show historical-method amounts."))


def _style_fig(fig, **layout_kw):
    fig.update_layout(**plotly_layout(**layout_kw))
    return fig


def _render_curves(report: dict):
    series = report["series"]
    dates = series["dates"]
    col1, col2 = st.columns(2)
    with col1:
        fig = go.Figure(go.Scatter(
            x=dates, y=series["nav"], mode="lines", name=tr("净值", "NAV"),
            line=dict(color=PLOTLY_COLORS["primary"], width=2),
            fill="tozeroy",
            fillcolor="rgba(37, 99, 235, 0.08)",
        ))
        _style_fig(fig, title=tr("组合净值曲线（当前权重口径，归一）",
                                 "Portfolio NAV (current weights, normalized)"), height=340)
        show_plotly(fig)
    with col2:
        fig = go.Figure(go.Scatter(
            x=dates, y=[-d for d in series["drawdown"]],
            mode="lines", fill="tozeroy", name=tr("回撤", "Drawdown"),
            line=dict(color=PLOTLY_COLORS["ask"], width=2),
            fillcolor="rgba(220, 38, 38, 0.1)",
        ))
        _style_fig(fig, title=tr("回撤曲线", "Drawdown"), height=340, yaxis_tickformat=".1%")
        show_plotly(fig)


def _render_exposures(report: dict):
    f = report["factor"]
    col1, col2 = st.columns(2)
    with col1:
        iw = pd.Series(f["industry_weights"]).sort_values(ascending=False)
        fig = px.pie(
            values=iw.values, names=iw.index,
            title=tr("行业权重分布", "Industry Weights"), hole=0.45,
            color_discrete_sequence=[
                PLOTLY_COLORS["primary"], PLOTLY_COLORS["signal"],
                PLOTLY_COLORS["bid"], PLOTLY_COLORS["ask"],
                "#0EA5E9", "#8B5CF6", "#94A3B8",
            ],
        )
        _style_fig(fig, height=360, margin=dict(t=48, b=20, l=20, r=20))
        show_plotly(fig)
    with col2:
        se = pd.Series(f["style_exposures"])
        fig = px.bar(
            x=se.index, y=se.values,
            title=tr("风格因子暴露（BETA 为对沪深300 收缩后回归）",
                     "Style Factor Exposure (BETA uses shrinkage regression on CSI 300)"),
            labels={"x": tr("因子", "Factor"), "y": tr("组合暴露", "Portfolio Exposure")},
        )
        fig.update_traces(marker_color=PLOTLY_COLORS["signal"])
        _style_fig(fig, height=360)
        show_plotly(fig)

    st.markdown(tr(
        f"**因子模型分解**：组合日波动率（因子模型口径）为 "
        f"`{f['sigma_factor_model']:.3%}`，其中共同因子解释 "
        f"`{f['factor_var_share']:.1%}` 的方差，特有风险占 `{f['specific_var_share']:.1%}`。",
        f"**Factor-model decomposition**: daily portfolio volatility is "
        f"`{f['sigma_factor_model']:.3%}`. Common factors explain "
        f"`{f['factor_var_share']:.1%}` of variance and specific risk explains `{f['specific_var_share']:.1%}`.",
    ))
    fc = pd.Series(f["factor_contributions"]).head(10)
    fig = px.bar(
        x=fc.values, y=fc.index, orientation="h",
        title=tr("因子风险贡献 Top 10（占组合方差比例）",
                 "Top 10 Factor Risk Contributions (share of variance)"),
        labels={"x": tr("方差贡献占比", "Variance Contribution"),
                "y": tr("因子", "Factor")},
    )
    fig.update_traces(marker_color=PLOTLY_COLORS["primary"])
    _style_fig(fig, height=380, xaxis_tickformat=".1%",
               yaxis=dict(autorange="reversed",
                          gridcolor=PLOTLY_COLORS["grid"],
                          tickfont=dict(family="Inter, sans-serif", size=11)))
    show_plotly(fig)


def _render_shapley(report: dict):
    df = pd.DataFrame(report["holdings"])
    df = df.sort_values("shapley_vol", ascending=False)
    fig = px.bar(
        df, x="shapley_vol", y="name", orientation="h",
        title=tr("Shapley 风险归因（各持仓对组合日波动率的贡献）",
                 "Shapley Risk Attribution (contribution to daily volatility)"),
        labels={"shapley_vol": tr("波动率贡献", "Volatility Contribution"),
                "name": tr("股票", "Stock")},
        hover_data={"shapley_share": ":.1%", "weight": ":.1%"},
    )
    fig.update_traces(marker_color=PLOTLY_COLORS["primary"])
    _style_fig(fig, height=400, xaxis_tickformat=".2%",
               yaxis=dict(autorange="reversed",
                          gridcolor=PLOTLY_COLORS["grid"],
                          tickfont=dict(family="Inter, sans-serif", size=11)))
    show_plotly(fig)
    st.caption(tr(
        "Shapley 值满足有效性公理：各持仓贡献之和等于组合总波动率；"
        "n≤15 时精确枚举全部子集计算，否则采用排列蒙特卡洛近似。",
        "Shapley values satisfy efficiency: holding contributions sum to total portfolio volatility. "
        "All subsets are enumerated exactly when n≤15; otherwise permutation Monte Carlo is used.",
    ))


def _render_stress(report: dict):
    df = pd.DataFrame(report["stress_tests"])
    show = pd.DataFrame({
        tr("情景", "Scenario"): df["scenario"],
        tr("类型", "Type"): df["type"],
        tr("期间", "Period"): df["period"].fillna(""),
        tr("指数收益", "Index Return"): df["index_return"].map(
            lambda x: f"{x:+.1%}" if pd.notna(x) else "—"),
        tr("组合损益（beta 映射）", "Portfolio P&L (beta mapped)"):
            df["portfolio_pnl"].map(lambda x: f"{x:+.2%}"),
        tr("组合损益（个股真实回放）", "Portfolio P&L (stock replay)"): df.apply(
            lambda r: tr(f"{r['replay_pnl']:+.2%}（覆盖 {r['coverage']:.0%}）",
                         f"{r['replay_pnl']:+.2%} ({r['coverage']:.0%} coverage)")
            if pd.notna(r["replay_pnl"]) else "—", axis=1),
        tr("损益金额", "P&L Amount"): df["pnl_amount"].map(lambda x: f"{x:+,.0f} CNY"),
    })
    st.dataframe(show, hide_index=True, use_container_width=True)
    st.caption(tr(
        "历史情景采用 beta 映射法（组合损失 ≈ Σ wᵢ·βᵢ·R指数）；"
        "个股真实回放口径对情景期已上市的持仓用真实收益，未上市部分回退 beta 映射，"
        "覆盖率为按权重计的真实数据比例。金额按当前股票市值折算。",
        "Historical scenarios use beta mapping (portfolio loss ≈ Σ wᵢ·βᵢ·index return). "
        "Stock replay uses realized returns for listed holdings and beta mapping otherwise. "
        "Coverage is weight-adjusted and amounts use current stock value.",
    ))


def _render_holdings(report: dict):
    df = pd.DataFrame(report["holdings"])
    show = pd.DataFrame({
        tr("代码", "Ticker"): df["ts_code"], tr("名称", "Name"): df["name"],
        tr("行业", "Industry"): df["industry"],
        tr("股数", "Shares"): df["shares"].map(lambda x: f"{x:,.0f}"),
        tr("成本价", "Cost Price"): df["cost_price"].map(lambda x: f"{x:.2f}"),
        tr("现价", "Price"): df["price"].map(lambda x: f"{x:.2f}"),
        tr("市值", "Market Value"): df["market_value"].map(lambda x: f"{x:,.0f}"),
        tr("权重", "Weight"): df["weight"].map(lambda x: f"{x:.2%}"),
        tr("浮动盈亏", "Unrealized P&L"): df["unrealized_pnl"].map(lambda x: f"{x:+,.0f}"),
        tr("浮盈比例", "Unrealized P&L %"): df["unrealized_pnl_pct"].map(lambda x: f"{x:+.2%}"),
        tr("风险贡献", "Risk Contribution"): df["shapley_vol"].map(lambda x: f"{x:.2%}"),
        tr("风险占比", "Risk Share"): df["shapley_share"].map(lambda x: f"{x:.1%}"),
    })
    st.dataframe(show, hide_index=True, use_container_width=True)


def _render_history():
    section_title(tr("告警历史", "Alert History"), "DATABASE")
    try:
        data = get("/alerts/history")
        alerts = data["alerts"]
        if alerts:
            df = pd.DataFrame(alerts)[["date", "level", "rule", "message", "status"]]
            df.columns = [tr("日期", "Date"), tr("级别", "Level"),
                          tr("规则", "Rule"), tr("内容", "Message"),
                          tr("状态", "Status")]
            st.dataframe(df, hide_index=True, use_container_width=True)
        else:
            empty_state(tr("暂无历史告警", "No historical alerts"),
                        tr("日终任务或手动计算后会写入告警记录。",
                           "Alerts are recorded after end-of-day jobs or manual calculations."),
                        icon="circle-check")
    except Exception as exc:
        st.error(tr(f"读取告警历史失败：{exc}", f"Unable to load alert history: {exc}"))

    section_title(tr("VaR 历史走势", "VaR History"), "risk_metrics_daily")
    try:
        hist = get("/risk/metrics/history", params={"metric": "var95_hist"})["history"]
        if len(hist) >= 2:
            df = pd.DataFrame(hist)
            fig = px.line(df, x="date", y="value",
                          title=tr("95% 日 VaR（历史法）", "95% Daily VaR (Historical)"),
                          labels={"date": tr("日期", "Date"), "value": "VaR"})
            fig.update_traces(line_color=PLOTLY_COLORS["primary"])
            _style_fig(fig, height=320, yaxis_tickformat=".2%")
            show_plotly(fig)
        else:
            empty_state(
                tr("时间序列不足", "Insufficient history"),
                tr("每日日终任务或手动计算后写入，需至少 2 天数据。",
                   "Metrics are written by end-of-day jobs or manual calculations; at least two days are required."),
                icon="line-chart",
            )
    except Exception as exc:
        st.error(tr(f"读取指标历史失败：{exc}", f"Unable to load metric history: {exc}"))


def render(role: str):
    page_header(
        tr("组合风险管理", "Portfolio Risk Management"),
        tr("账户净值、VaR/CVaR、暴露与压力情景 — 专业风险管理台。",
           "A professional view of NAV, VaR/CVaR, exposures, and stress scenarios."),
        eyebrow="Panel · Risk Desk",
        icon="shield-alert",
        status=tr("研究员模式" if role == "researcher" else "投资者模式",
                  "RESEARCHER MODE" if role == "researcher" else "INVESTOR MODE"),
    )

    if role == "researcher":
        p1, p2 = st.columns([3, 1], vertical_alignment="bottom")
        with p1:
            cov_method = st.selectbox(
                tr("协方差估计方法", "Covariance Estimator"),
                options=list(COV_METHOD_LABELS),
                format_func=_cov_label,
            )
        with p2:
            if st.button(tr("重新计算", "Recalculate"), use_container_width=True, type="primary"):
                st.cache_data.clear()
    else:
        cov_method = "ledoit_wolf"
        if st.button(tr("重新计算", "Recalculate"), type="primary"):
            st.cache_data.clear()

    _portfolio_editor()

    try:
        with st.spinner(tr("计算风险报告中（首次运行需拉取行情数据）…",
                           "Calculating the risk report (the first run fetches market data)…")):
            report = st.cache_data(ttl=600, show_spinner=False)(_load_report)(cov_method)
    except ApiError as exc:
        st.error(str(exc))
        return
    except Exception as exc:
        empty_state(
            tr("无法连接后端", "Unable to connect to backend"),
            tr(f"请确认 FastAPI 已启动（uvicorn backend.main:app）。{exc}",
               f"Confirm that FastAPI is running (uvicorn backend.main:app). {exc}"),
            icon="circle-alert",
        )
        return

    source_labels = {
        "tushare": tr("tushare 真实行情", "Tushare live market data"),
        "akshare": tr("akshare 真实行情（前复权）", "AkShare live market data (forward-adjusted)"),
    }
    source_label = source_labels.get(
        report["data_source"], tr("模拟数据（真实数据源均不可用）",
                                  "Simulated data (live sources unavailable)"))
    ticker_bar([
        ("AS OF", report["as_of"]),
        ("SOURCE", source_label),
        ("OBS", f"{report['n_obs']}d"),
        ("COV", _cov_label(report["cov_method"])),
    ])

    _render_account(report)
    _render_summary(report)
    _render_alerts(report)

    if role == "investor":
        section_title("VaR / CVaR", "THREE METHODS")
        _render_var_table(report)
        section_title(tr("净值与回撤曲线", "Curves"), "NAV · DRAWDOWN")
        _render_curves(report)
        section_title(tr("持仓明细", "Holdings"), "POSITION BOOK")
        _render_holdings(report)
    else:
        tabs = st.tabs([
            tr("VaR/CVaR 与净值", "VaR/CVaR & NAV"),
            tr("因子/行业暴露", "Factor / Industry Exposure"),
            tr("Shapley 风险归因", "Shapley Attribution"),
            tr("压力测试", "Stress Tests"),
            tr("持仓明细", "Holdings"),
            tr("告警与指标历史", "Alerts & Metric History"),
        ])
        with tabs[0]:
            section_title(tr("三种方法 VaR / CVaR 对比", "Three-Method VaR / CVaR Comparison"))
            _render_var_table(report)
            _render_curves(report)
        with tabs[1]:
            _render_exposures(report)
        with tabs[2]:
            _render_shapley(report)
        with tabs[3]:
            section_title(tr("压力测试", "Stress Tests"), tr("情景 · 回放", "SCENARIOS · REPLAY"))
            _render_stress(report)
        with tabs[4]:
            _render_holdings(report)
        with tabs[5]:
            _render_history()
