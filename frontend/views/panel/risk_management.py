"""组合风险管理页面（任务一，完整实现）。

投资者视图：账户概览、风险评分、核心 VaR/CVaR、告警提示。
研究员视图：另加因子/行业暴露、Shapley 归因、压力测试、告警与指标历史、方法学参数。
"""
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from frontend.api_client import ApiError, get, post, put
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
    "ledoit_wolf": "Ledoit-Wolf 收缩",
    "sample": "样本协方差",
    "ewma": "EWMA (λ=0.94)",
}


def _load_report(cov_method: str):
    return post("/risk/report", json={"cov_method": cov_method})


def _portfolio_editor():
    with st.expander("持仓编辑（股数 + 成本价，权重自动按市值计算）", expanded=False):
        data = get("/portfolio")
        df = pd.DataFrame(data["holdings"])[
            ["ts_code", "name", "industry", "shares", "cost_price"]]
        edited = st.data_editor(
            df, num_rows="dynamic", hide_index=True,
            column_config={
                "ts_code": st.column_config.TextColumn("代码", required=True),
                "name": st.column_config.TextColumn("名称", disabled=True),
                "industry": st.column_config.TextColumn("行业", disabled=True),
                "shares": st.column_config.NumberColumn("股数", min_value=0, step=100),
                "cost_price": st.column_config.NumberColumn(
                    "成本价", min_value=0.0, step=0.01, format="%.2f"),
            },
            key="portfolio_editor",
        )
        cash = st.number_input(
            "账户现金（元）", min_value=0.0,
            value=float(data.get("cash", 0.0)), step=10000.0)
        if st.button("保存持仓", type="primary"):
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
                st.success("持仓已保存，重新计算风险报告中…")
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
    section_title("Risk Alerts", "RULE ENGINE")
    alerts = report["alerts"]
    if not alerts:
        alert_row("当前无风险告警", level="ok")
        return
    alert_row(f"共 {len(alerts)} 条风险告警", level="danger")
    for a in alerts:
        lvl = {"高": "danger", "中": "warn", "低": "warn"}.get(a["level"], "warn")
        alert_row(f"<strong>[{a['level']}] {a['rule']}</strong>：{a['message']}", level=lvl)


def _render_account(report: dict):
    acc = report["account"]
    pnl = acc["total_unrealized_pnl"]
    section_title("Account", "NAV DESK")
    metric_grid([
        {"label": "账户净值 NAV", "value": f"{acc['nav']:,.0f}",
         "delta": "CNY", "icon": "wallet", "tone": "signal"},
        {"label": "股票市值", "value": f"{acc['stock_value']:,.0f}",
         "delta": "CNY", "icon": "bar-chart-2"},
        {"label": "现金", "value": f"{acc['cash']:,.0f}",
         "delta": "CNY", "icon": "briefcase"},
        {"label": "浮动盈亏", "value": f"{pnl:+,.0f}",
         "delta": "unrealized", "icon": "trending-up",
         "tone": "bid" if pnl >= 0 else "ask",
         "delta_tone": "up" if pnl >= 0 else "down"},
    ])


def _render_summary(report: dict):
    s = report["summary"]
    vc = report["var_cvar"]
    va = report["var_amounts"]
    score = _risk_score(report)
    tone = "bid" if score < 40 else ("signal" if score < 70 else "ask")
    section_title("Risk Snapshot", "VaR · VOL · DRAWDOWN")
    metric_grid([
        {"label": "风险评分", "value": f"{score}/100",
         "delta": "越高越危险", "icon": "shield-alert", "tone": tone},
        {"label": "95% 日 VaR", "value": f"{vc['95']['historical']['var']:.2%}",
         "delta": f"-{va['var95_amount']:,.0f} 元", "icon": "activity", "tone": "ask"},
        {"label": "95% 日 CVaR", "value": f"{vc['95']['historical']['cvar']:.2%}",
         "delta": f"-{va['cvar95_amount']:,.0f} 元", "icon": "radar", "tone": "ask"},
        {"label": "年化波动率", "value": f"{s['annualized_volatility']:.2%}",
         "icon": "line-chart", "tone": "signal"},
        {"label": "最大回撤", "value": f"{s['max_drawdown']:.2%}",
         "icon": "trending-up", "tone": "ask"},
    ], columns=5)


def _render_var_table(report: dict):
    vc = report["var_cvar"]
    method_names = {
        "parametric": "参数法（正态）",
        "historical": "历史模拟法",
        "monte_carlo": "蒙特卡洛法",
    }
    rows = []
    for m_key, m_name in method_names.items():
        rows.append({
            "方法": m_name,
            "95% VaR": f"{vc['95'][m_key]['var']:.2%}",
            "95% CVaR": f"{vc['95'][m_key]['cvar']:.2%}",
            "99% VaR": f"{vc['99'][m_key]['var']:.2%}",
            "99% CVaR": f"{vc['99'][m_key]['cvar']:.2%}",
        })
    st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True)
    st.caption("比例口径为占股票市值；顶部指标卡同时给出金额口径（历史法）。")


def _style_fig(fig, **layout_kw):
    fig.update_layout(**plotly_layout(**layout_kw))
    return fig


def _render_curves(report: dict):
    series = report["series"]
    dates = series["dates"]
    col1, col2 = st.columns(2)
    with col1:
        fig = go.Figure(go.Scatter(
            x=dates, y=series["nav"], mode="lines", name="净值",
            line=dict(color=PLOTLY_COLORS["primary"], width=2),
            fill="tozeroy",
            fillcolor="rgba(37, 99, 235, 0.08)",
        ))
        _style_fig(fig, title="组合净值曲线（当前权重口径，归一）", height=340)
        show_plotly(fig)
    with col2:
        fig = go.Figure(go.Scatter(
            x=dates, y=[-d for d in series["drawdown"]],
            mode="lines", fill="tozeroy", name="回撤",
            line=dict(color=PLOTLY_COLORS["ask"], width=2),
            fillcolor="rgba(220, 38, 38, 0.1)",
        ))
        _style_fig(fig, title="回撤曲线", height=340, yaxis_tickformat=".1%")
        show_plotly(fig)


def _render_exposures(report: dict):
    f = report["factor"]
    col1, col2 = st.columns(2)
    with col1:
        iw = pd.Series(f["industry_weights"]).sort_values(ascending=False)
        fig = px.pie(
            values=iw.values, names=iw.index, title="行业权重分布", hole=0.45,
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
            title="风格因子暴露（BETA 为对沪深300 收缩后回归）",
            labels={"x": "因子", "y": "组合暴露"},
        )
        fig.update_traces(marker_color=PLOTLY_COLORS["signal"])
        _style_fig(fig, height=360)
        show_plotly(fig)

    st.markdown(
        f"**因子模型分解**：组合日波动率（因子模型口径）为 "
        f"`{f['sigma_factor_model']:.3%}`，其中共同因子解释 "
        f"`{f['factor_var_share']:.1%}` 的方差，特有风险占 `{f['specific_var_share']:.1%}`。"
    )
    fc = pd.Series(f["factor_contributions"]).head(10)
    fig = px.bar(
        x=fc.values, y=fc.index, orientation="h",
        title="因子风险贡献 Top 10（占组合方差比例）",
        labels={"x": "方差贡献占比", "y": "因子"},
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
        title="Shapley 风险归因（各持仓对组合日波动率的贡献）",
        labels={"shapley_vol": "波动率贡献", "name": "股票"},
        hover_data={"shapley_share": ":.1%", "weight": ":.1%"},
    )
    fig.update_traces(marker_color=PLOTLY_COLORS["primary"])
    _style_fig(fig, height=400, xaxis_tickformat=".2%",
               yaxis=dict(autorange="reversed",
                          gridcolor=PLOTLY_COLORS["grid"],
                          tickfont=dict(family="Inter, sans-serif", size=11)))
    show_plotly(fig)
    st.caption(
        "Shapley 值满足有效性公理：各持仓贡献之和等于组合总波动率；"
        "n≤15 时精确枚举全部子集计算，否则采用排列蒙特卡洛近似。"
    )


def _render_stress(report: dict):
    df = pd.DataFrame(report["stress_tests"])
    show = pd.DataFrame({
        "情景": df["scenario"],
        "类型": df["type"],
        "期间": df["period"].fillna(""),
        "指数收益": df["index_return"].map(
            lambda x: f"{x:+.1%}" if pd.notna(x) else "—"),
        "组合损益（beta 映射）": df["portfolio_pnl"].map(lambda x: f"{x:+.2%}"),
        "组合损益（个股真实回放）": df.apply(
            lambda r: f"{r['replay_pnl']:+.2%}（覆盖 {r['coverage']:.0%}）"
            if pd.notna(r["replay_pnl"]) else "—", axis=1),
        "损益金额": df["pnl_amount"].map(lambda x: f"{x:+,.0f} 元"),
    })
    st.dataframe(show, hide_index=True, use_container_width=True)
    st.caption(
        "历史情景采用 beta 映射法（组合损失 ≈ Σ wᵢ·βᵢ·R指数）；"
        "个股真实回放口径对情景期已上市的持仓用真实收益，未上市部分回退 beta 映射，"
        "覆盖率为按权重计的真实数据比例。金额按当前股票市值折算。"
    )


def _render_holdings(report: dict):
    df = pd.DataFrame(report["holdings"])
    show = pd.DataFrame({
        "代码": df["ts_code"], "名称": df["name"], "行业": df["industry"],
        "股数": df["shares"].map(lambda x: f"{x:,.0f}"),
        "成本价": df["cost_price"].map(lambda x: f"{x:.2f}"),
        "现价": df["price"].map(lambda x: f"{x:.2f}"),
        "市值": df["market_value"].map(lambda x: f"{x:,.0f}"),
        "权重": df["weight"].map(lambda x: f"{x:.2%}"),
        "浮动盈亏": df["unrealized_pnl"].map(lambda x: f"{x:+,.0f}"),
        "浮盈比例": df["unrealized_pnl_pct"].map(lambda x: f"{x:+.2%}"),
        "风险贡献": df["shapley_vol"].map(lambda x: f"{x:.2%}"),
        "风险占比": df["shapley_share"].map(lambda x: f"{x:.1%}"),
    })
    st.dataframe(show, hide_index=True, use_container_width=True)


def _render_history():
    section_title("告警历史", "DATABASE")
    try:
        data = get("/alerts/history")
        alerts = data["alerts"]
        if alerts:
            df = pd.DataFrame(alerts)[["date", "level", "rule", "message", "status"]]
            df.columns = ["日期", "级别", "规则", "内容", "状态"]
            st.dataframe(df, hide_index=True, use_container_width=True)
        else:
            empty_state("暂无历史告警", "日终任务或手动计算后会写入告警记录。",
                        icon="circle-check")
    except Exception as exc:
        st.error(f"读取告警历史失败：{exc}")

    section_title("VaR 历史走势", "risk_metrics_daily")
    try:
        hist = get("/risk/metrics/history", params={"metric": "var95_hist"})["history"]
        if len(hist) >= 2:
            df = pd.DataFrame(hist)
            fig = px.line(df, x="date", y="value", title="95% 日 VaR（历史法）",
                          labels={"date": "日期", "value": "VaR"})
            fig.update_traces(line_color=PLOTLY_COLORS["primary"])
            _style_fig(fig, height=320, yaxis_tickformat=".2%")
            show_plotly(fig)
        else:
            empty_state(
                "时间序列不足",
                "每日日终任务或手动计算后写入，需至少 2 天数据。",
                icon="line-chart",
            )
    except Exception as exc:
        st.error(f"读取指标历史失败：{exc}")


def render(role: str):
    page_header(
        "组合风险管理",
        "账户净值、VaR/CVaR、暴露与压力情景 — 专业风险管理台。",
        eyebrow="Panel · Risk Desk",
        icon="shield-alert",
        status=f"{role.upper()} MODE",
    )

    if role == "研究员":
        p1, p2 = st.columns([3, 1], vertical_alignment="bottom")
        with p1:
            cov_method = st.selectbox(
                "协方差估计方法",
                options=list(COV_METHOD_LABELS),
                format_func=COV_METHOD_LABELS.get,
            )
        with p2:
            if st.button("重新计算", use_container_width=True, type="primary"):
                st.cache_data.clear()
    else:
        cov_method = "ledoit_wolf"
        if st.button("重新计算", type="primary"):
            st.cache_data.clear()

    _portfolio_editor()

    try:
        with st.spinner("计算风险报告中（首次运行需拉取行情数据）…"):
            report = st.cache_data(ttl=600, show_spinner=False)(_load_report)(cov_method)
    except ApiError as exc:
        st.error(str(exc))
        return
    except Exception as exc:
        empty_state(
            "无法连接后端",
            f"请确认 FastAPI 已启动（uvicorn backend.main:app）。{exc}",
            icon="circle-alert",
        )
        return

    source_labels = {
        "tushare": "tushare 真实行情",
        "akshare": "akshare 真实行情（前复权）",
    }
    source_label = source_labels.get(
        report["data_source"], "模拟数据（真实数据源均不可用）")
    ticker_bar([
        ("AS OF", report["as_of"]),
        ("SOURCE", source_label),
        ("OBS", f"{report['n_obs']}d"),
        ("COV", COV_METHOD_LABELS[report["cov_method"]]),
    ])

    _render_account(report)
    _render_summary(report)
    _render_alerts(report)

    if role == "投资者":
        section_title("VaR / CVaR", "THREE METHODS")
        _render_var_table(report)
        section_title("Curves", "NAV · DRAWDOWN")
        _render_curves(report)
        section_title("Holdings", "POSITION BOOK")
        _render_holdings(report)
    else:
        tabs = st.tabs([
            "VaR/CVaR 与净值", "因子/行业暴露", "Shapley 风险归因",
            "压力测试", "持仓明细", "告警与指标历史",
        ])
        with tabs[0]:
            section_title("三种方法 VaR / CVaR 对比")
            _render_var_table(report)
            _render_curves(report)
        with tabs[1]:
            _render_exposures(report)
        with tabs[2]:
            _render_shapley(report)
        with tabs[3]:
            section_title("压力测试", "情景 · 回放")
            _render_stress(report)
        with tabs[4]:
            _render_holdings(report)
        with tabs[5]:
            _render_history()
