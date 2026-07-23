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
    section_title("持仓管理", "编辑股数 / 成本价 / 现金")
    with st.expander("✏️ 点击展开，修改我的持仓", expanded=False):
        st.caption(
            "在下表增删行或直接改数字：**股数**、**成本价**、**现金**；"
            "权重、市值由系统按最新价自动算出，不需要手填。改完点击"
            "「保存持仓」，下方所有风险指标会用新持仓重新计算（首次约需几秒）。"
        )
        data = get("/portfolio")
        df = pd.DataFrame(data["holdings"])[
            ["ts_code", "name", "industry", "shares", "cost_price"]]
        edited = st.data_editor(
            df, num_rows="dynamic", hide_index=True,
            column_config={
                "ts_code": st.column_config.TextColumn(
                    "代码", required=True, help="股票代码，格式如 600519.SH / 000858.SZ"),
                "name": st.column_config.TextColumn("名称", disabled=True),
                "industry": st.column_config.TextColumn("行业", disabled=True),
                "shares": st.column_config.NumberColumn(
                    "股数", min_value=0, step=100, help="持有的股票数量"),
                "cost_price": st.column_config.NumberColumn(
                    "成本价", min_value=0.0, step=0.01, format="%.2f",
                    help="买入时的平均成本价（元/股），用于计算浮动盈亏"),
            },
            key="portfolio_editor",
        )
        cash = st.number_input(
            "账户现金（元）", min_value=0.0,
            value=float(data.get("cash", 0.0)), step=10000.0,
            help="账户里未买股票的现金部分，不计入风险计算（现金没有市场风险）")
        if st.button("💾 保存持仓", type="primary"):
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


def _render_data_quality_warning(report: dict):
    """数据源可信度不是全局一刀切：逐持仓标出模拟数据，避免个别标的
    降级为 synthetic 时被整份报告的高真实数据占比掩盖。"""
    dq = report.get("data_quality")
    if not dq:
        return
    by_holding = dq.get("by_holding", {})
    fake_codes = [c for c, s in by_holding.items() if s not in ("tushare", "akshare")]
    if not fake_codes:
        return
    names = {h["ts_code"]: h["name"] for h in report["holdings"]}
    label = "、".join(f"{names.get(c, c)}（{c}）" for c in fake_codes)
    alert_row(
        f"以下持仓当前使用<strong>模拟行情数据</strong>（非 tushare/akshare 真实数据）："
        f"{label}。这些标的相关的 VaR、因子暴露、Shapley 归因、压力测试数字仅供参考，"
        f"不代表真实市场风险。可运行 <code>scripts/panel/check_data_sources.py</code> 排查数据源。",
        level="danger",
    )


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
         "delta": "CNY", "icon": "wallet", "tone": "signal",
         "help": "NAV = 股票市值 + 现金，是账户当前总价值。"},
        {"label": "股票市值", "value": f"{acc['stock_value']:,.0f}",
         "delta": "CNY", "icon": "bar-chart-2",
         "help": "所有持仓按最新价计算的市值合计，下方风险指标都基于这部分计算。"},
        {"label": "现金", "value": f"{acc['cash']:,.0f}",
         "delta": "CNY", "icon": "briefcase",
         "help": "未买入股票的现金部分，不参与风险计算（现金没有市场涨跌风险）。"},
        {"label": "浮动盈亏", "value": f"{pnl:+,.0f}",
         "delta": "unrealized", "icon": "trending-up",
         "tone": "bid" if pnl >= 0 else "ask",
         "delta_tone": "up" if pnl >= 0 else "down",
         "help": "还没卖出、按当前价折算的账面盈亏，等于「现价 - 成本价」乘以股数的合计。"},
    ])


def _render_summary(report: dict):
    s = report["summary"]
    vc = report["var_cvar"]
    va = report["var_amounts"]
    score = _risk_score(report)
    tone = "bid" if score < 40 else ("signal" if score < 70 else "ask")
    bt_label, bt_passed = _backtest_pass_summary(report)
    bt_tone = "bid" if bt_passed else ("ask" if bt_passed is False else "")
    section_title("Risk Snapshot", "VaR · VOL · DRAWDOWN · 回测")
    metric_grid([
        {"label": "风险评分", "value": f"{score}/100",
         "delta": "越高越危险", "icon": "shield-alert", "tone": tone,
         "help": "综合右边的 VaR、最大回撤、告警数量加权算出的 0~100 参考分，"
                 "不是行业标准指标，只用来快速感知风险高低。"},
        {"label": "95% 日 VaR", "value": f"{vc['95']['historical']['var']:.2%}",
         "delta": f"-{va['var95_amount']:,.0f} 元", "icon": "activity", "tone": "ask",
         "help": "正常市场下，未来 1 个交易日有 95% 的把握，账户股票部分不会亏超过这个"
                 "比例（右下角为对应的估算金额）。"},
        {"label": "95% 日 CVaR", "value": f"{vc['95']['historical']['cvar']:.2%}",
         "delta": f"-{va['cvar95_amount']:,.0f} 元", "icon": "radar", "tone": "ask",
         "help": "如果真的落入最坏的 5% 情形，平均会亏掉的比例——比 VaR 更悲观，"
                 "回答「万一真出事，能有多惨」。"},
        {"label": "年化波动率", "value": f"{s['annualized_volatility']:.2%}",
         "icon": "line-chart", "tone": "signal",
         "help": "把每日涨跌幅的波动放大到一年的尺度，数值越大代表净值起伏越剧烈。"},
        {"label": "最大回撤", "value": f"{s['max_drawdown']:.2%}",
         "icon": "trending-up", "tone": "ask",
         "help": "过去这段历史里，账户净值从最高点到之后最低点，曾经缩水的最大比例。"},
        {"label": "VaR 回测（95%）", "value": bt_label,
         "delta": "Kupiec 检验", "icon": "circle-check" if bt_passed else "circle-alert",
         "tone": bt_tone,
         "help": "用历史数据倒查「95% VaR 这个预测准不准」：模型说 95% 把握不会亏这么多，"
                 "历史上真实超出的次数是否符合预期。「通过」= 历史上说得准，"
                 "详见下方 Tab「VaR 回测」。"},
    ], columns=3)


def _render_var_table(report: dict):
    vc = report["var_cvar"]
    alert_row(
        "<strong>人话翻译</strong>：VaR 是「正常情况下最多可能亏多少」，"
        "CVaR 是「万一真出事，平均会亏多少」——CVaR 数字总是比 VaR 更大（更悲观）。"
        "下表的参数法/历史模拟法/蒙特卡洛法是三种不同的统计估算方式，"
        "结果越接近说明估算越稳健；三者用的是同一段历史数据，"
        "真正检验「估得准不准」要看上面 Risk Snapshot 里的「VaR 回测」卡片。",
        level="info",
    )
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
    _render_uncertainty(report)


def _render_uncertainty(report: dict):
    """VaR 是点估计，样本量有限必然带来抽样误差；协方差矩阵条件数反映
    估计的稳定性。把这些不确定性摊开展示，而不是只给一个看似精确的数字。"""
    u = report.get("uncertainty")
    if not u:
        return
    with st.expander("方法学与估计不确定性", expanded=False):
        ci95, ci99 = u["var95_hist_ci"], u["var99_hist_ci"]
        st.markdown(
            f"- **95% 历史法 VaR 的抽样不确定性**（bootstrap 90% 区间）："
            f"`{ci95['low']:.2%} ~ {ci95['high']:.2%}`\n"
            f"- **99% 历史法 VaR 的抽样不确定性**：`{ci99['low']:.2%} ~ {ci99['high']:.2%}`\n"
            f"- 协方差矩阵条件数：`{u['cov_condition_number']:.1f}`"
            f"（经验上 >100 视为病态，估计误差会被放大，建议改用 Ledoit-Wolf 收缩）\n"
            f"- 有效样本：`{u['n_obs']}` 个观测 / `{u['n_assets']}` 只标的"
            f"（约 `{u['obs_per_asset']:.0f}` 倍资产数；经验法则建议 ≥ 20~30 倍以保证协方差矩阵稳定）"
        )
        st.caption(
            "区间越宽 / 条件数越大 / 观测倍数越低，说明当前历史窗口下 VaR 估计的"
            "抽样噪声越大，数字本身应作为区间而非精确值看待。"
        )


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
    st.caption(
        "⚠️ 口径说明：以上净值/回撤为「假设当前持仓权重在历史区间内保持不变」"
        "的历史模拟回放，用于评估当前组合的历史风险特征，"
        "**并非账户真实历史净值**（不反映实际加减仓、买卖时点与已实现盈亏）。"
    )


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


def _backtest_pass_summary(report: dict) -> tuple[str, bool | None]:
    """给 Risk Snapshot 用的一句话摘要：95% VaR 回测是否通过。"""
    bt = report.get("backtest") or {}
    if bt.get("insufficient_data"):
        return "样本不足", None
    bc = bt.get("by_confidence", {}).get("95")
    if not bc:
        return "样本不足", None
    passed = bc["kupiec"]["pass"]
    return ("通过" if passed else "未通过"), passed


def _render_backtest(report: dict):
    section_title("VaR 回测", "KUPIEC POF TEST · 样本外滚动检验")
    bt = report.get("backtest")
    if not bt or bt.get("insufficient_data"):
        empty_state(
            "历史数据不足，无法回测",
            "滚动回测需要至少 310 个交易日的样本外观测，通常因组合含新上市标的、"
            "个股历史交集过短所致。",
            icon="circle-alert",
        )
        return

    alert_row(
        "<strong>人话翻译</strong>：把这项检验通俗理解成——过去这么多个交易日里，"
        "模型说「最多亏这么多」的天数上限，和账户实际超出这个上限的天数，对不对得上。"
        "对得上（p-value > 0.05）就是「历史上说得准」，对不上就说明这个 VaR 模型"
        "可能低估或高估了真实风险。",
        level="info",
    )
    st.caption(
        f"方法：将当前持仓权重回放到尽量长的历史区间，每个时点仅用其之前 "
        f"{bt['window']} 个交易日数据估计历史法 VaR（不使用未来信息），"
        "检验该时点实际收益是否击穿 VaR；再用 Kupiec 覆盖率检验判断违约率是否落在"
        "统计上可接受的区间内（p-value > 0.05 视为模型校准良好）。"
        "口径同样假设权重历史不变，用于检验 VaR 模型本身是否可信，而非账户真实历史表现。"
    )

    for key, label in (("95", "95% VaR"), ("99", "99% VaR")):
        bc = bt["by_confidence"].get(key)
        if not bc:
            continue
        kp = bc["kupiec"]
        passed = kp.get("pass")
        metric_grid([
            {"label": f"{label} 样本外观测数", "value": f"{bc['n_obs']:,}", "icon": "activity",
             "help": "用于检验的历史交易日数量（不含用来估计 VaR 的窗口期），越多结果越可靠。"},
            {"label": "实际违约次数", "value": f"{bc['n_violations']}",
             "delta": f"预期约 {bc['expected_violations']:.1f} 次", "icon": "shield-alert",
             "help": "历史上账户实际亏损超过「当天 VaR 预测上限」的天数。"},
            {"label": "实际违约率", "value": f"{bc['violation_rate']:.2%}",
             "delta": f"名义水平 {bc['expected_rate']:.0%}", "icon": "line-chart",
             "help": "实际违约次数 ÷ 观测天数，理论上应接近右边的名义水平"
                     "（如 95% VaR 对应 5%）。"},
            {"label": "Kupiec p-value", "value": f"{kp['p_value']:.3f}",
             "delta": "> 0.05 视为通过", "icon": "circle-check" if passed else "circle-alert",
             "tone": "bid" if passed else "ask",
             "help": "统计检验得出的可信度分数：大于 0.05 说明「实际违约率」和「理论预期」"
                     "没有显著差异，模型历史上校准良好；小于 0.05 则说明可能失准。"},
        ], columns=4)
        alert_row(
            f"<strong>{label} 回测{'通过' if passed else '未通过'}</strong>："
            f"LR 统计量 {kp['lr_stat']:.2f}，p-value {kp['p_value']:.3f}"
            + ("，实际违约率与名义水平无显著差异，VaR 模型历史校准良好。" if passed
               else "，实际违约率显著偏离名义水平，VaR 可能低估/高估了真实风险，"
                    "建议复核协方差估计方法或收益分布假设（如改用厚尾分布/EWMA）。"),
            level="ok" if passed else "danger",
        )
        if bc.get("recent_violation_dates"):
            st.caption(f"最近违约日期：{'、'.join(bc['recent_violation_dates'])}")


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


_SOURCE_BADGE = {"tushare": "✅ tushare", "akshare": "✅ akshare"}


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
        "数据源": df.get("data_source", pd.Series(["tushare"] * len(df))).map(
            lambda s: _SOURCE_BADGE.get(s, "❌ 模拟数据")),
    })
    st.dataframe(show, hide_index=True, use_container_width=True)
    st.caption(
        "「风险贡献/风险占比」= 这只股票对账户整体波动率的贡献大小与占比"
        "（贡献之和等于账户总波动率，权重高不代表风险占比一定高，还要看波动和相关性）；"
        "「数据源」标出这只股票的行情是否为 tushare/akshare 真实数据，"
        "❌ 模拟数据的标的相关风险数字仅供参考。"
    )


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
    real_weight = report.get("data_quality", {}).get("real_data_weight", 1.0)
    ticker_bar([
        ("AS OF", report["as_of"]),
        ("SOURCE", source_label),
        ("REAL DATA", f"{real_weight:.0%}"),
        ("OBS", f"{report['n_obs']}d"),
        ("COV", COV_METHOD_LABELS[report["cov_method"]]),
    ])

    _render_data_quality_warning(report)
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
            "VaR/CVaR 与净值", "VaR 回测", "因子/行业暴露", "Shapley 风险归因",
            "压力测试", "持仓明细", "告警与指标历史",
        ])
        with tabs[0]:
            section_title("三种方法 VaR / CVaR 对比")
            _render_var_table(report)
            _render_curves(report)
        with tabs[1]:
            _render_backtest(report)
        with tabs[2]:
            _render_exposures(report)
        with tabs[3]:
            _render_shapley(report)
        with tabs[4]:
            section_title("压力测试", "情景 · 回放")
            _render_stress(report)
        with tabs[5]:
            _render_holdings(report)
        with tabs[6]:
            _render_history()
