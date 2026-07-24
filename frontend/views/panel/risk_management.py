"""组合风险体检：输入持仓，理解可能的损失，获得可执行的风险提示。"""
import html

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
from frontend.ui.agent_context import set_agent_context
from frontend.ui.pet_signals import notify_pet
from frontend.ui.components import PLOTLY_COLORS

COV_METHOD_LABELS = {
    "ledoit_wolf": ("Ledoit-Wolf 收缩", "Ledoit-Wolf Shrinkage"),
    "sample": ("样本协方差", "Sample Covariance"),
    "ewma": ("EWMA (λ=0.94)", "EWMA (λ=0.94)"),
}

_RISK_STEP_KEY = "_fs_risk_management_step"
_RISK_FLASH_KEY = "_fs_risk_management_saved"
_STEP_HOLDINGS = "holdings"
_STEP_REPORT = "report"


def _cov_label(value: str) -> str:
    zh, en = COV_METHOD_LABELS.get(value, (value, value))
    return tr(zh, en)


def _load_report(cov_method: str):
    return post("/risk/report", json={"cov_method": cov_method})


def _normalize_ts_code(value: str) -> str:
    code = value.strip().upper()
    if code.isdigit() and len(code) == 6:
        suffix = "SH" if code.startswith(("5", "6", "9")) else "SZ"
        code = f"{code}.{suffix}"
    parts = code.split(".")
    if len(parts) != 2 or len(parts[0]) != 6 or not parts[0].isdigit() \
            or parts[1] not in {"SH", "SZ"}:
        raise ValueError(tr(
            f"股票代码“{value}”格式不正确，请输入 600519 或 600519.SH 这样的 A 股代码。",
            f"Ticker “{value}” is invalid. Use an A-share code such as 600519 or 600519.SH.",
        ))
    return code


def _holding_payload(edited: pd.DataFrame) -> list[dict]:
    holdings = []
    for row_no, row in edited.iterrows():
        raw_code = str(row.get("ts_code", "")).strip()
        shares = pd.to_numeric(row.get("shares"), errors="coerce")
        cost_price = pd.to_numeric(row.get("cost_price"), errors="coerce")
        if not raw_code and pd.isna(shares) and pd.isna(cost_price):
            continue
        if not raw_code or pd.isna(shares) or shares <= 0:
            raise ValueError(tr(
                f"第 {row_no + 1} 行未填完：只需填写股票代码和持有股数。",
                f"Row {row_no + 1} is incomplete. Enter ticker and shares.",
            ))
        if not pd.isna(cost_price) and cost_price <= 0:
            raise ValueError(tr(
                f"第 {row_no + 1} 行的买入成本必须大于 0，或直接留空。",
                f"Purchase price in row {row_no + 1} must be positive or left blank.",
            ))
        holdings.append({
            "ts_code": _normalize_ts_code(raw_code),
            "shares": float(shares),
            "cost_price": None if pd.isna(cost_price) else float(cost_price),
        })
    if not holdings:
        raise ValueError(tr("请至少输入一只持仓。", "Enter at least one holding."))
    codes = [item["ts_code"] for item in holdings]
    if len(codes) != len(set(codes)):
        raise ValueError(tr("存在重复的股票代码，请合并股数后再分析。",
                            "Duplicate tickers found. Combine their shares before analysis."))
    return holdings


def _set_risk_step(step: str) -> None:
    st.session_state[_RISK_STEP_KEY] = step


def _portfolio_editor() -> bool:
    section_title(tr("输入当前持仓", "Enter current holdings"),
                  tr("必填：代码 · 股数", "REQUIRED: TICKER · SHARES"))
    st.caption(tr(
        "输入 6 位 A 股代码即可，例如 600519。系统会按最新市价自动计算每只股票在账户中的占比。",
        "Enter a six-digit A-share ticker such as 600519. We calculate each holding's account weight using the latest price.",
    ))
    with st.container(border=True):
        data = get("/portfolio")
        df = pd.DataFrame(data.get("holdings") or []).reindex(
            columns=["ts_code", "shares", "cost_price"]
        )
        with st.form("portfolio_analysis_form"):
            edited = st.data_editor(
                df, num_rows="dynamic", hide_index=True, use_container_width=True,
                column_config={
                    "ts_code": st.column_config.TextColumn(
                        tr("股票代码", "Ticker"), required=True,
                        help=tr("例如 600519 或 600519.SH", "For example, 600519 or 600519.SH")),
                    "shares": st.column_config.NumberColumn(
                        tr("持有股数", "Shares"), min_value=0.01, step=100.0, required=True),
                    "cost_price": st.column_config.NumberColumn(
                        tr("买入成本（可选）", "Purchase price (optional)"),
                        min_value=0.01, step=0.01, format="%.2f",
                        help=tr("仅用于展示浮动盈亏，不影响风险分析。",
                                "Used only for unrealized P&L; it does not affect risk analysis.")),
                },
                key="portfolio_editor",
            )
            cash = st.number_input(
                tr("账户现金（元，可选）", "Cash balance (CNY, optional)"),
                min_value=0.0, value=float(data.get("cash", 0.0)), step=10000.0,
                help=tr("现金会降低整体账户的市场风险。",
                        "Cash reduces the market risk of the overall account."),
            )
            submitted = st.form_submit_button(
                tr("保存持仓并生成报告", "Save holdings and generate report"),
                type="primary", use_container_width=True,
            )
        if submitted:
            try:
                holdings = _holding_payload(edited)
                put("/portfolio", json={"cash": cash, "holdings": holdings})
                st.cache_data.clear()
                st.session_state[_RISK_STEP_KEY] = _STEP_REPORT
                st.session_state[_RISK_FLASH_KEY] = True
                return True
            except (ApiError, ValueError) as exc:
                st.error(str(exc))
    return False


def _render_report_controls() -> bool:
    """Show the portfolio context and report actions without a visible stepper."""
    data = get("/portfolio")
    holdings = data.get("holdings") or []
    cash = float(data.get("cash") or 0.0)
    tickers = [html.escape(str(item.get("ts_code") or "—")) for item in holdings]
    preview = " · ".join(tickers[:4])
    if len(tickers) > 4:
        preview += tr(f" · 另 {len(tickers) - 4} 只", f" · +{len(tickers) - 4} more")

    with st.container(border=True):
        info_col, update_col, refresh_col = st.columns(
            [5.2, 1.25, 1.45], vertical_alignment="center"
        )
        with info_col:
            st.markdown(
                f"""
                <div class="fs-risk-context" role="status">
                  <span class="fs-risk-context__dot" aria-hidden="true"></span>
                  <span class="fs-risk-context__copy">
                    <strong>{tr(f'当前分析基于 {len(holdings)} 只持仓', f'Analysis based on {len(holdings)} holdings')}</strong>
                    <small>{preview or tr('暂无代码', 'No tickers')} · {tr('现金', 'Cash')} ¥{cash:,.0f}</small>
                  </span>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with update_col:
            st.button(
                tr("更新持仓", "Update holdings"),
                key="risk_update_holdings",
                type="secondary",
                use_container_width=True,
                on_click=_set_risk_step,
                args=(_STEP_HOLDINGS,),
            )
        with refresh_col:
            refresh = st.button(
                tr("重新分析", "Reanalyze"),
                key="risk_reanalyze",
                type="secondary",
                use_container_width=True,
            )
    return refresh


def _risk_score(report: dict) -> int:
    """兼容旧报告的降级评分；新报告由后端返回可解释综合分。"""
    if "risk_assessment" in report:
        return int(report["risk_assessment"]["score"])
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
    label_zh = "、".join(f"{names.get(c, c)}（{c}）" for c in fake_codes)
    label_en = ", ".join(f"{names.get(c, c)} ({c})" for c in fake_codes)
    alert_row(
        tr(
            f"以下持仓当前使用<strong>模拟行情数据</strong>（非 tushare/akshare 真实数据）："
            f"{label_zh}。这些标的相关的 VaR、因子暴露、Shapley 归因、压力测试数字仅供参考，"
            f"不代表真实市场风险。可运行 <code>scripts/panel/check_data_sources.py</code> 排查数据源。",
            f"The following holdings currently use <strong>simulated market data</strong> "
            f"(not real tushare/akshare data): {label_en}. VaR, factor exposure, Shapley "
            f"attribution, and stress-test figures for these tickers are for reference only "
            f"and do not reflect real market risk. Run <code>scripts/panel/check_data_sources.py"
            f"</code> to diagnose the data source.",
        ),
        level="danger",
    )


def _render_alerts(report: dict):
    section_title(tr("风险告警", "Risk Alerts"), "RULE ENGINE")
    alerts = report["alerts"]
    if not alerts:
        alert_row(tr("当前无风险告警", "No active risk alerts"), level="ok")
        return
    alert_row(tr(f"共 {len(alerts)} 条风险告警", f"{len(alerts)} risk alerts"), level="danger")
    for a in alerts:
        lvl = {"高": "danger", "中": "warn", "低": "warn"}.get(a["level"], "warn")
        level_text = html.escape(str(a["level"]))
        rule_text = html.escape(str(a["rule"]))
        message_text = html.escape(str(a["message"]))
        alert_row(f"<strong>[{level_text}] {rule_text}</strong>：{message_text}", level=lvl)


def _render_account(report: dict):
    acc = report["account"]
    pnl = acc["total_unrealized_pnl"]
    exposure = report.get("risk_assessment", {}).get(
        "stock_exposure", acc["stock_value"] / acc["nav"] if acc["nav"] else 0)
    section_title(tr("账户概览", "Account overview"), tr("你输入的持仓", "YOUR HOLDINGS"))
    metric_grid([
        {"label": tr("账户总资产", "Total account value"), "value": f"¥{acc['nav']:,.0f}",
         "delta": tr("股票 + 现金", "Stocks + cash"), "icon": "wallet", "tone": "signal",
         "help": tr("NAV = 股票市值 + 现金，是账户当前总价值。",
                    "NAV = equity value + cash, the account's current total value.")},
        {"label": tr("股票仓位", "Equity exposure"), "value": f"{exposure:.1%}",
         "delta": tr(f"市值 ¥{acc['stock_value']:,.0f}", f"Value ¥{acc['stock_value']:,.0f}"),
         "icon": "bar-chart-2",
         "help": tr("所有持仓按最新价计算的市值合计，下方风险指标都基于这部分计算。",
                    "Total market value of all holdings at the latest price; the risk metrics below are based on this.")},
        {"label": tr("现金缓冲", "Cash buffer"), "value": f"¥{acc['cash']:,.0f}",
         "delta": tr("已纳入风险计算", "Included in risk calculations"), "icon": "briefcase",
         "help": tr("未买入股票的现金部分，不参与风险计算（现金没有市场涨跌风险）。",
                    "The cash not invested in stocks; excluded from risk calculations since cash has no market risk.")},
        {"label": tr("浮动盈亏", "Unrealized P&L"), "value": f"{pnl:+,.0f}",
         "delta": tr("元，尚未卖出", "CNY, not realized"), "icon": "trending-up",
         "tone": "bid" if pnl >= 0 else "ask",
         "delta_tone": "up" if pnl >= 0 else "down",
         "help": tr("还没卖出、按当前价折算的账面盈亏，等于「现价 - 成本价」乘以股数的合计。",
                    "Unrealized book gain or loss at the current price, before selling: "
                    "(current price − cost price) × shares, summed across holdings.")},
    ])


def _render_summary(report: dict):
    s = report["summary"]
    va = report["var_amounts"]
    section_title(tr("你的关键风险数字", "Your key risk numbers"),
                  tr("按账户总资产计算", "BASED ON TOTAL ACCOUNT VALUE"))
    metric_grid([
        {"label": tr("组合年化波动", "Annualized volatility"),
         "value": f"{s['annualized_volatility']:.1%}",
         "delta": tr("反映历史价格起伏，不等于年化亏损",
                     "Historical price variation, not annual loss"),
         "icon": "activity", "tone": "signal"},
        {"label": tr("约 20 天一遇的损失线", "1-in-20-day loss threshold"),
         "value": f"¥{va['var95_amount']:,.0f}",
         "delta": tr("100 个交易日约有 5 天可能亏得更多",
                     "About 5 in 100 trading days may lose more"),
         "icon": "activity", "tone": "ask"},
        {"label": tr("极端不利日均值", "Avg. loss on extreme days"),
         "value": f"¥{va['cvar95_amount']:,.0f}",
         "delta": tr("最差 5% 交易日的平均损失", "Average loss among the worst 5% of days"),
         "icon": "radar", "tone": "ask"},
        {"label": tr("历史最大跌幅", "Worst historical decline"), "value": f"{s['max_drawdown']:.1%}",
         "delta": tr("从阶段高点到低点", "From a previous peak to trough"),
         "icon": "trending-down", "tone": "ask"},
    ])


RISK_COMPONENT_LABELS = {
    "tail_loss": ("极端日损失", "Extreme-day loss"),
    "drawdown": ("历史回撤", "Historical drawdown"),
    "volatility": ("价格波动", "Price volatility"),
    "position_concentration": ("单只股票集中", "Single-stock concentration"),
    "industry_concentration": ("行业集中", "Sector concentration"),
}


def _risk_component_label(key: str) -> str:
    zh, en = RISK_COMPONENT_LABELS.get(key, (key, key))
    return tr(zh, en)


def _render_diagnosis(report: dict):
    assessment = report.get("risk_assessment", {})
    score = _risk_score(report)
    level = assessment.get("level", "moderate")
    labels = {
        "low": tr("偏低风险", "Low risk"),
        "moderate": tr("中等风险", "Moderate risk"),
        "high": tr("偏高风险", "High risk"),
        "very_high": tr("很高风险", "Very high risk"),
    }
    descriptions = {
        "low": tr("当前损失压力和集中度整体可控，仍建议定期更新持仓。",
                  "Current loss pressure and concentration appear contained. Keep holdings updated."),
        "moderate": tr("组合有一定波动和下行压力，需要关注排名靠前的风险来源。",
                       "The portfolio has meaningful volatility and downside pressure. Review the leading risk drivers."),
        "high": tr("组合对不利行情较敏感，建议优先降低高贡献持仓或过度集中部分。",
                   "The portfolio is sensitive to adverse markets. Reduce leading contributors or excessive concentration first."),
        "very_high": tr("当前尾部损失、回撤或集中度已处于高压区，建议先降风险再扩大仓位。",
                        "Tail loss, drawdown, or concentration is in a high-pressure range. Reduce risk before adding exposure."),
    }
    top_drivers = assessment.get("top_drivers", [])
    driver_text = " · ".join(_risk_component_label(key) for key in top_drivers)
    st.markdown(
        f"""
        <div class="fs-risk-diagnosis fs-risk-diagnosis--{level}">
          <div class="fs-risk-diagnosis__score">
            <span class="fs-risk-diagnosis__number">{score}</span>
            <span class="fs-risk-diagnosis__denom">/ 100</span>
          </div>
          <div class="fs-risk-diagnosis__copy">
            <div class="fs-risk-diagnosis__eyebrow">{tr('风险体检结论', 'RISK CHECK RESULT')}</div>
            <h2>{labels.get(level, labels['moderate'])}</h2>
            <p>{descriptions.get(level, descriptions['moderate'])}</p>
            <div class="fs-risk-diagnosis__drivers">{tr('主要来源', 'Leading drivers')}：{driver_text or tr('暂无明显高压项', 'No major driver identified')}</div>
          </div>
          <div class="fs-risk-diagnosis__meter" role="progressbar"
               aria-label="{tr('风险评分', 'Risk score')}"
               aria-valuemin="0" aria-valuemax="100" aria-valuenow="{score}">
            <div class="fs-risk-diagnosis__track"><span style="width:{score}%"></span></div>
            <div class="fs-risk-diagnosis__scale"><span>{tr('低', 'Low')}</span><span>{tr('中', 'Medium')}</span><span>{tr('高', 'High')}</span></div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _render_risk_drivers(report: dict):
    assessment = report.get("risk_assessment", {})
    components = assessment.get("components", {})
    if components:
        driver_df = pd.DataFrame({
            tr("风险来源", "Risk driver"): [_risk_component_label(k) for k in components],
            tr("压力值", "Pressure"): list(components.values()),
        }).sort_values(tr("压力值", "Pressure"))
        fig = px.bar(
            driver_df,
            x=tr("压力值", "Pressure"), y=tr("风险来源", "Risk driver"),
            orientation="h", text=tr("压力值", "Pressure"),
            title=tr("哪些因素在抬高风险？", "What is pushing risk higher?"),
            range_x=[0, 100],
        )
        fig.update_traces(
            marker_color=[PLOTLY_COLORS["ask"] if value >= 70 else PLOTLY_COLORS["primary"]
                          for value in driver_df[tr("压力值", "Pressure")]],
            texttemplate="%{text:.0f}", textposition="outside",
            hovertemplate="%{y}<br>" + tr("压力值：", "Pressure: ") + "%{x:.0f}/100<extra></extra>",
        )
        _style_fig(fig, height=320, xaxis_title=tr("压力值（0-100）", "Pressure (0-100)"),
                   yaxis_title="", showlegend=False, margin=dict(t=56, b=40, l=24, r=36))
        show_plotly(fig)
        st.caption(tr(
            "压力值用于比较不同风险来源，不是亏损概率。综合分按尾部损失 30%、回撤 25%、波动 20%、个股集中 15%、行业集中 10% 加权。",
            "Pressure compares risk drivers; it is not a loss probability. The score weights tail loss 30%, drawdown 25%, volatility 20%, stock concentration 15%, and sector concentration 10%.",
        ))


def _build_actions(report: dict) -> list[str]:
    assessment = report.get("risk_assessment", {})
    holdings = sorted(report.get("holdings", []), key=lambda item: item.get("shapley_share", 0), reverse=True)
    actions = []
    for driver in assessment.get("top_drivers", []):
        if driver == "position_concentration" and holdings:
            top = max(holdings, key=lambda item: item.get("account_weight", item.get("weight", 0)))
            weight = top.get("account_weight", top.get("weight", 0))
            actions.append(tr(
                f"检查最大持仓「{top['name']}」：它占账户 {weight:.1%}。如果超出你的单股上限，可分批降低仓位。",
                f"Review the largest holding, {top['name']}, at {weight:.1%} of the account. Trim gradually if this exceeds your single-stock limit.",
            ))
        elif driver == "industry_concentration":
            factor = report.get("factor", {})
            industries = factor.get("industry_weights", {})
            if industries:
                name, weight = max(industries.items(), key=lambda item: item[1])
                actions.append(tr(
                    f"分散「{name}」行业暴露：当前占账户 {weight:.1%}，可考虑增加低相关行业或现金缓冲。",
                    f"Diversify the {name} sector exposure, currently {weight:.1%} of the account, with lower-correlated sectors or more cash.",
                ))
        elif driver == "tail_loss":
            amount = report["var_amounts"]["cvar95_amount"]
            actions.append(tr(
                f"先确认你能否承受约 ¥{amount:,.0f} 的极端单日平均损失；若不能，优先降低股票总仓位。",
                f"Confirm you can tolerate an average extreme-day loss near ¥{amount:,.0f}. If not, reduce total equity exposure first.",
            ))
        elif driver == "drawdown":
            actions.append(tr(
                f"为账户设定可接受的回撤上限。历史样本中最大回撤为 {report['summary']['max_drawdown']:.1%}。",
                f"Set an acceptable account drawdown limit. The historical sample reached {report['summary']['max_drawdown']:.1%}.",
            ))
        elif driver == "volatility":
            if holdings:
                top = holdings[0]
                actions.append(tr(
                    f"优先检查风险贡献最高的「{top['name']}」（占组合风险 {top['shapley_share']:.1%}），而不是只看它最近是否盈利。",
                    f"Review {top['name']} first; it contributes {top['shapley_share']:.1%} of portfolio risk. Don't focus only on whether it's been profitable lately.",
                ))
    if not actions:
        actions.append(tr("当前没有明显高压项；建议在仓位变化或市场剧烈波动后重新分析。",
                          "No dominant risk driver right now. Re-run the analysis after position changes or sharp market moves."))
    return list(dict.fromkeys(actions))[:3]


def _render_actions(report: dict):
    section_title(tr("建议动作", "Suggested actions"),
                  tr("按影响大小排序", "ORDERED BY IMPACT"))
    actions = _build_actions(report)
    for index, action in enumerate(dict.fromkeys(actions)):
        alert_row(f"<strong>{index + 1}</strong>&nbsp;&nbsp;{html.escape(action)}",
                  level="danger" if report.get("risk_assessment", {}).get("level") in {"high", "very_high"} else "warn",
                  icon="arrow-right")


def _build_findings(report: dict) -> list[str]:
    assessment = report.get("risk_assessment", {})
    findings = []
    drivers = assessment.get("top_drivers", [])
    if drivers:
        findings.append(tr(
            "主要风险来源是" + "、".join(_risk_component_label(key) for key in drivers) + "。",
            "The leading risk drivers are " + ", ".join(_risk_component_label(key) for key in drivers) + ".",
        ))

    holdings = sorted(
        report.get("holdings", []),
        key=lambda item: item.get("shapley_share", 0),
        reverse=True,
    )
    if holdings:
        top = holdings[0]
        account_weight = top.get("account_weight", top.get("weight", 0))
        findings.append(tr(
            f"「{top['name']}」贡献了 {top['shapley_share']:.1%} 的组合风险，"
            f"占账户资金 {account_weight:.1%}。",
            f"{top['name']} contributes {top['shapley_share']:.1%} of portfolio risk "
            f"and {account_weight:.1%} of account value.",
        ))

    stress_rows = [
        row for row in report.get("stress_tests", [])
        if row.get("pnl_amount") is not None
    ]
    if stress_rows:
        worst = min(stress_rows, key=lambda row: row["pnl_amount"])
        findings.append(tr(
            f"在已测试情景中，「{worst['scenario']}」影响最大，估算损失约 "
            f"¥{abs(worst['pnl_amount']):,.0f}。",
            f"Among tested scenarios, {worst['scenario']} has the largest impact, "
            f"with an estimated loss of about ¥{abs(worst['pnl_amount']):,.0f}.",
        ))
    return findings[:3]


def _simple_report_html(report: dict) -> str:
    """生成可打印、可独立打开的一页 HTML 风险简报。"""
    assessment = report.get("risk_assessment", {})
    account = report["account"]
    summary = report["summary"]
    amounts = report["var_amounts"]
    level = assessment.get("level", "moderate")
    level_text = {
        "low": tr("偏低", "Low"),
        "moderate": tr("中等", "Moderate"),
        "high": tr("偏高", "High"),
        "very_high": tr("很高", "Very high"),
    }.get(level, level)
    score = assessment.get("score", _risk_score(report))
    exposure = assessment.get(
        "stock_exposure",
        account["stock_value"] / account["nav"] if account["nav"] else 0,
    )
    findings = _build_findings(report)
    actions = _build_actions(report)

    def esc(value) -> str:
        return html.escape(str(value))

    def list_html(items: list[str]) -> str:
        return "".join(f"<li>{esc(item)}</li>" for item in items)

    holding_rows = []
    for item in sorted(
        report.get("holdings", []),
        key=lambda row: row.get("account_weight", row.get("weight", 0)),
        reverse=True,
    ):
        holding_rows.append(
            "<tr>"
            f"<td>{esc(item['name'])}</td>"
            f"<td>{esc(item['ts_code'])}</td>"
            f"<td>{item.get('account_weight', item.get('weight', 0)):.1%}</td>"
            f"<td>{item.get('shapley_share', 0):.1%}</td>"
            "</tr>"
        )

    stress_rows = []
    downside = sorted(
        (row for row in report.get("stress_tests", []) if (row.get("pnl_amount") or 0) < 0),
        key=lambda row: row["pnl_amount"],
    )[:3]
    for row in downside:
        stress_rows.append(
            "<tr>"
            f"<td>{esc(row['scenario'])}</td>"
            f"<td>{row['portfolio_pnl']:.1%}</td>"
            f"<td>−¥{abs(row['pnl_amount']):,.0f}</td>"
            "</tr>"
        )

    title = tr("FinSight 组合风险简报", "FinSight Portfolio Risk Brief")
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<style>
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; background: #f8fafc; color: #0f172a;
          font-family: Inter, "Microsoft YaHei", Arial, sans-serif; }}
  main {{ max-width: 920px; margin: 32px auto; padding: 32px;
          background: #fff; border: 1px solid #e5e7eb; border-radius: 16px; }}
  header {{ display: flex; justify-content: space-between; gap: 24px;
            padding-bottom: 24px; border-bottom: 1px solid #e5e7eb; }}
  h1 {{ margin: 0 0 8px; font-size: 26px; }}
  h2 {{ margin: 28px 0 12px; font-size: 17px; }}
  p, li, td, th {{ font-size: 14px; line-height: 1.65; }}
  .muted {{ color: #64748b; }}
  .score {{ min-width: 150px; padding: 16px; text-align: center;
            background: #eff6ff; border-radius: 12px; }}
  .score strong {{ display: block; color: #2563eb; font-size: 32px; }}
  .metrics {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; margin-top: 24px; }}
  .metric {{ padding: 16px; border: 1px solid #e5e7eb; border-radius: 12px; }}
  .metric span {{ display: block; color: #64748b; font-size: 12px; }}
  .metric strong {{ display: block; margin-top: 8px; font-size: 20px; }}
  .two {{ display: grid; grid-template-columns: 1fr 1fr; gap: 24px; }}
  .box {{ padding: 0 18px; border-left: 3px solid #2563eb; }}
  table {{ width: 100%; border-collapse: collapse; }}
  th, td {{ padding: 9px 10px; text-align: left; border-bottom: 1px solid #e5e7eb; }}
  th {{ color: #64748b; font-size: 12px; }}
  footer {{ margin-top: 28px; padding-top: 16px; border-top: 1px solid #e5e7eb;
            color: #64748b; font-size: 12px; line-height: 1.6; }}
  @media print {{ body {{ background: #fff; }} main {{ margin: 0; border: 0; }} }}
  @media (max-width: 700px) {{
    main {{ margin: 0; padding: 20px; border: 0; border-radius: 0; }}
    header, .two {{ display: block; }} .score {{ margin-top: 16px; }}
    .metrics {{ grid-template-columns: 1fr 1fr; }}
  }}
</style>
</head>
<body><main>
  <header>
    <div>
      <h1>{esc(title)}</h1>
      <p class="muted">{tr("数据截止", "Data as of")} {esc(report['as_of'])}
      · {tr("行情来源", "Source")} {esc(report['data_source'])}
      · {len(report.get('holdings', []))} {tr("项持仓", "holdings")}</p>
    </div>
    <div class="score"><span>{tr("综合风险", "Overall risk")}</span>
      <strong>{esc(level_text)}</strong><small>{score}/100</small></div>
  </header>
  <div class="metrics">
    <div class="metric"><span>{tr("账户总资产", "Account value")}</span><strong>¥{account['nav']:,.0f}</strong></div>
    <div class="metric"><span>{tr("股票仓位", "Equity exposure")}</span><strong>{exposure:.1%}</strong></div>
    <div class="metric"><span>{tr("约 20 天一遇损失线", "1-in-20-day loss")}</span><strong>¥{amounts['var95_amount']:,.0f}</strong></div>
    <div class="metric"><span>{tr("历史最大跌幅", "Max drawdown")}</span><strong>{summary['max_drawdown']:.1%}</strong></div>
  </div>
  <div class="two">
    <section><h2>{tr("主要发现", "Key findings")}</h2><div class="box"><ol>{list_html(findings)}</ol></div></section>
    <section><h2>{tr("建议动作", "Suggested actions")}</h2><div class="box"><ol>{list_html(actions)}</ol></div></section>
  </div>
  <h2>{tr("持仓概览", "Holdings overview")}</h2>
  <table><thead><tr><th>{tr("名称", "Name")}</th><th>{tr("代码", "Ticker")}</th>
    <th>{tr("账户占比", "Account share")}</th><th>{tr("风险贡献", "Risk share")}</th></tr></thead>
    <tbody>{''.join(holding_rows)}</tbody></table>
  <h2>{tr("最不利的三个压力情景", "Three most adverse stress scenarios")}</h2>
  <table><thead><tr><th>{tr("情景", "Scenario")}</th><th>{tr("组合影响", "Portfolio impact")}</th>
    <th>{tr("估算损失", "Estimated loss")}</th></tr></thead><tbody>{''.join(stress_rows)}</tbody></table>
  <footer>{tr(
      "说明：风险简报使用账户总资产口径，现金作为风险缓冲；主要损失估计在等权历史法和近期加权历史法中取更保守值。"
      "压力测试和历史结果不是未来收益或最大损失的保证。",
      "Note: This brief uses total account value and treats cash as a risk buffer. The primary loss estimate takes the more "
      "conservative of equal-weighted and recency-weighted historical methods. Stress tests and historical results do not "
      "guarantee future returns or maximum losses."
  )}</footer>
</main></body></html>"""


def _render_simple_report(report: dict):
    section_title(tr("一页风险简报", "One-page risk brief"),
                  tr("结论 · 发现 · 行动", "CONCLUSION · FINDINGS · ACTION"))
    account = report["account"]
    assessment = report.get("risk_assessment", {})
    exposure = assessment.get(
        "stock_exposure",
        account["stock_value"] / account["nav"] if account["nav"] else 0,
    )
    st.markdown(
        f"""
        <div class="fs-report-facts">
          <span>{tr('账户总资产', 'Account value')} <strong>¥{account['nav']:,.0f}</strong></span>
          <span>{tr('股票仓位', 'Equity exposure')} <strong>{exposure:.1%}</strong></span>
          <span>{tr('持仓数量', 'Holdings')} <strong>{len(report.get('holdings', []))}</strong></span>
          <span>{tr('数据截止', 'As of')} <strong>{html.escape(report['as_of'])}</strong></span>
        </div>
        """,
        unsafe_allow_html=True,
    )
    left, right = st.columns(2)
    with left:
        with st.container(border=True):
            st.markdown(f"#### {tr('主要发现', 'Key findings')}")
            for finding in _build_findings(report):
                st.markdown(f"- {finding}")
    with right:
        with st.container(border=True):
            st.markdown(f"#### {tr('建议动作', 'Suggested actions')}")
            for action in _build_actions(report):
                st.markdown(f"- {action}")

    report_html = _simple_report_html(report)
    st.download_button(
        tr("下载一页风险简报", "Download one-page risk brief"),
        data=report_html.encode("utf-8"),
        file_name=f"FinSight_risk_brief_{report['as_of']}.html",
        mime="text/html",
        icon=":material/download:",
        use_container_width=True,
    )
    st.caption(tr(
        "下载后可直接用浏览器打开或打印为 PDF。",
        "Open the downloaded file in a browser or print it as PDF.",
    ))


def _render_var_table(report: dict):
    vc = report["var_cvar"]
    alert_row(
        tr(
            "<strong>人话翻译</strong>：VaR 是「正常情况下最多可能亏多少」，"
            "CVaR 是「万一真出事，平均会亏多少」——CVaR 数字总是比 VaR 更大（更悲观）。"
            "下表的参数法/历史模拟法/蒙特卡洛法是三种不同的统计估算方式，"
            "结果越接近说明估算越稳健；三者用的是同一段历史数据，"
            "真正检验「估得准不准」要看上面 Risk Snapshot 里的「VaR 回测」卡片。",
            "<strong>In plain terms</strong>: VaR is roughly \"the most you'd normally expect "
            "to lose,\" while CVaR is \"if things do go wrong, how much you'd lose on average\" "
            "— CVaR is always the larger, more pessimistic number. The parametric, historical, "
            "and Monte Carlo methods below are three different statistical estimation "
            "approaches; the closer they agree, the more robust the estimate. All three use the "
            "same historical window, so the real test of accuracy is the VaR backtest card "
            "further down.",
        ),
        level="info",
    )
    method_names = {
        "parametric": tr("参数法（正态）", "Parametric (Normal)"),
        "historical": tr("历史模拟法", "Historical Simulation"),
        "weighted_historical": tr("时间加权历史法（近期更重）",
                                  "Recency-weighted historical"),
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
    st.caption(tr(
        "比例均占账户总资产。主要结论在等权历史法与近期加权历史法中取更保守值：既反映近期变化，也避免忽略长样本的尾部损失。",
        "All percentages use total account value. The primary conclusion takes the more conservative of equal-weighted and recency-weighted historical estimates, reflecting recent changes without ignoring long-sample tail losses.",
    ))
    _render_uncertainty(report)


def _render_uncertainty(report: dict):
    """VaR 是点估计，样本量有限必然带来抽样误差；协方差矩阵条件数反映
    估计的稳定性。把这些不确定性摊开展示，而不是只给一个看似精确的数字。"""
    u = report.get("uncertainty")
    if not u:
        return
    with st.expander(tr("方法学与估计不确定性", "Methodology & Estimation Uncertainty"), expanded=False):
        ci95, ci99 = u["var95_hist_ci"], u["var99_hist_ci"]
        st.markdown(tr(
            f"- **95% 历史法 VaR 的抽样不确定性**（bootstrap 90% 区间）："
            f"`{ci95['low']:.2%} ~ {ci95['high']:.2%}`\n"
            f"- **99% 历史法 VaR 的抽样不确定性**：`{ci99['low']:.2%} ~ {ci99['high']:.2%}`\n"
            f"- 协方差矩阵条件数：`{u['cov_condition_number']:.1f}`"
            f"（经验上 >100 视为病态，估计误差会被放大，建议改用 Ledoit-Wolf 收缩）\n"
            f"- 有效样本：`{u['n_obs']}` 个观测 / `{u['n_assets']}` 只标的"
            f"（约 `{u['obs_per_asset']:.0f}` 倍资产数；经验法则建议 ≥ 20~30 倍以保证协方差矩阵稳定）",
            f"- **Sampling uncertainty of the 95% historical VaR** (bootstrap 90% interval): "
            f"`{ci95['low']:.2%} ~ {ci95['high']:.2%}`\n"
            f"- **Sampling uncertainty of the 99% historical VaR**: `{ci99['low']:.2%} ~ {ci99['high']:.2%}`\n"
            f"- Covariance matrix condition number: `{u['cov_condition_number']:.1f}` "
            f"(empirically, >100 is considered ill-conditioned, which amplifies estimation "
            f"error — consider switching to Ledoit-Wolf shrinkage)\n"
            f"- Effective sample: `{u['n_obs']}` observations / `{u['n_assets']}` assets "
            f"(about `{u['obs_per_asset']:.0f}`x the asset count; rule of thumb suggests "
            f"≥20-30x for a stable covariance matrix)",
        ))
        st.caption(tr(
            "区间越宽 / 条件数越大 / 观测倍数越低，说明当前历史窗口下 VaR 估计的"
            "抽样噪声越大，数字本身应作为区间而非精确值看待。",
            "Wider intervals, a higher condition number, or a lower observation multiple all "
            "indicate more sampling noise in the current VaR estimate — treat the figure as a "
            "range rather than a precise number.",
        ))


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
        _style_fig(fig, title=tr("如果一直持有当前组合，1 元历史上会如何变化",
                                 "How CNY 1 would have changed with today's portfolio"), height=340)
        show_plotly(fig)
    with col2:
        fig = go.Figure(go.Scatter(
            x=dates, y=[-d for d in series["drawdown"]],
            mode="lines", fill="tozeroy", name=tr("回撤", "Drawdown"),
            line=dict(color=PLOTLY_COLORS["ask"], width=2),
            fillcolor="rgba(220, 38, 38, 0.1)",
        ))
        _style_fig(fig, title=tr("历史上距离前期高点有多远", "Historical decline from prior peaks"),
                   height=340, yaxis_tickformat=".1%")
        show_plotly(fig)
    st.caption(tr(
        "⚠️ 口径说明：以上净值/回撤为「假设当前持仓权重在历史区间内保持不变」"
        "的历史模拟回放，用于评估当前组合的历史风险特征，"
        "**并非账户真实历史净值**（不反映实际加减仓、买卖时点与已实现盈亏）。",
        "⚠️ Methodology note: The NAV/drawdown above is a historical simulation that assumes "
        "today's holding weights stayed constant throughout the lookback window. It's meant to "
        "characterize the current portfolio's historical risk profile and **is not the "
        "account's actual historical NAV** (it doesn't reflect real trades, timing, or "
        "realized P&L).",
    ))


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


def _render_investor_sources(report: dict):
    df = pd.DataFrame(report["holdings"]).copy()
    if df.empty:
        return
    df["account_weight"] = df.get("account_weight", df["weight"])
    df = df.sort_values("shapley_share", ascending=False).head(10)
    long_df = pd.concat([
        pd.DataFrame({
            tr("持仓", "Holding"): df["name"],
            tr("占比", "Share"): df["shapley_share"],
            tr("类型", "Type"): tr("风险贡献", "Share of total risk"),
        }),
        pd.DataFrame({
            tr("持仓", "Holding"): df["name"],
            tr("占比", "Share"): df["account_weight"],
            tr("类型", "Type"): tr("资金占比", "Share of account value"),
        }),
    ], ignore_index=True)
    fig = px.bar(
        long_df, x=tr("占比", "Share"), y=tr("持仓", "Holding"),
        color=tr("类型", "Type"), orientation="h", barmode="group",
        color_discrete_map={
            tr("风险贡献", "Share of total risk"): PLOTLY_COLORS["ask"],
            tr("资金占比", "Share of account value"): PLOTLY_COLORS["primary"],
        },
    )
    _style_fig(fig, height=max(340, len(df) * 42), xaxis_tickformat=".0%",
               yaxis=dict(autorange="reversed", gridcolor=PLOTLY_COLORS["grid"]),
               margin=dict(t=44, b=36, l=24, r=24))
    show_plotly(fig)
    st.caption(tr(
        "红色明显高于蓝色，说明该持仓对组合波动的影响高于它占用的资金，是更值得优先检查的风险来源。",
        "When red clearly exceeds blue, the holding affects portfolio volatility more than the capital it uses and deserves priority review.",
    ))


def _render_investor_stress(report: dict):
    df = pd.DataFrame(report.get("stress_tests", []))
    if df.empty:
        return
    downside = df[df["portfolio_pnl"] < 0].nsmallest(6, "portfolio_pnl").sort_values("portfolio_pnl")
    if downside.empty:
        return
    fig = px.bar(
        downside, x="pnl_amount", y="scenario", orientation="h",
        title=tr("如果压力情景发生，当前账户可能损失多少？",
                 "How much might the account lose in stress scenarios?"),
        labels={"pnl_amount": tr("估算损益（元）", "Estimated P&L (CNY)"),
                "scenario": tr("情景", "Scenario")},
        text="pnl_amount",
    )
    fig.update_traces(
        marker_color=PLOTLY_COLORS["ask"], texttemplate="¥%{text:,.0f}", textposition="outside",
        hovertemplate="%{y}<br>" + tr("估算损益：", "Estimated P&L: ") + "¥%{x:,.0f}<extra></extra>",
    )
    _style_fig(fig, height=360, yaxis=dict(autorange="reversed", gridcolor=PLOTLY_COLORS["grid"]),
               margin=dict(t=64, b=40, l=24, r=64), showlegend=False)
    show_plotly(fig)
    st.caption(tr(
        "压力测试是基于当前持仓与历史关系的估算，不是对未来亏损的保证或上限。",
        "Stress tests estimate losses from current holdings and historical relationships; they are not guarantees or maximum possible losses.",
    ))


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
    section_title(tr("VaR 回测", "VaR Backtest"),
                  tr("KUPIEC POF TEST · 样本外滚动检验", "KUPIEC POF TEST · OUT-OF-SAMPLE ROLLING TEST"))
    bt = report.get("backtest")
    if not bt or bt.get("insufficient_data"):
        empty_state(
            tr("历史数据不足，无法回测", "Not enough history to backtest"),
            tr(
                "滚动回测需要至少 310 个交易日的样本外观测，通常因组合含新上市标的、"
                "个股历史交集过短所致。",
                "Rolling backtests need at least 310 out-of-sample trading days. This is "
                "usually caused by recently listed stocks or a short overlapping history "
                "across holdings.",
            ),
            icon="circle-alert",
        )
        return

    alert_row(
        tr(
            "<strong>人话翻译</strong>：把这项检验通俗理解成——过去这么多个交易日里，"
            "模型说「最多亏这么多」的天数上限，和账户实际超出这个上限的天数，对不对得上。"
            "对得上（p-value > 0.05）就是「历史上说得准」，对不上就说明这个 VaR 模型"
            "可能低估或高估了真实风险。",
            "<strong>In plain terms</strong>: think of this test as checking whether the "
            "number of days the model said \"you won't lose more than this\" actually lines up "
            "with the number of days the account really did lose more. A match (p-value > "
            "0.05) means the model has been accurate historically; a mismatch means this VaR "
            "model may be under- or overestimating real risk.",
        ),
        level="info",
    )
    st.caption(tr(
        f"方法：将当前持仓权重回放到尽量长的历史区间，每个时点仅用其之前 "
        f"{bt['window']} 个交易日数据估计历史法 VaR（不使用未来信息），"
        "检验该时点实际收益是否击穿 VaR；再用 Kupiec 覆盖率检验判断违约率是否落在"
        "统计上可接受的区间内（p-value > 0.05 视为模型校准良好）。"
        "口径同样假设权重历史不变，用于检验 VaR 模型本身是否可信，而非账户真实历史表现。",
        f"Method: current holding weights are replayed over as long a historical window as "
        f"available. At each point in time, historical VaR is estimated using only the "
        f"preceding {bt['window']} trading days (no look-ahead), and we check whether the "
        f"realized return breached that VaR. A Kupiec coverage test then checks whether the "
        f"violation rate falls within a statistically acceptable range (p-value > 0.05 is "
        f"considered well-calibrated). This also assumes constant weights, so it tests "
        f"whether the VaR model itself is trustworthy — not the account's actual historical "
        f"performance.",
    ))

    for key, label in (("95", "95% VaR"), ("99", "99% VaR")):
        bc = bt["by_confidence"].get(key)
        if not bc:
            continue
        kp = bc["kupiec"]
        passed = kp.get("pass")
        metric_grid([
            {"label": tr(f"{label} 样本外观测数", f"{label} out-of-sample observations"),
             "value": f"{bc['n_obs']:,}", "icon": "activity",
             "help": tr("用于检验的历史交易日数量（不含用来估计 VaR 的窗口期），越多结果越可靠。",
                        "Number of historical trading days used for the test (excluding the "
                        "window used to estimate VaR); more is more reliable.")},
            {"label": tr("实际违约次数", "Actual violations"), "value": f"{bc['n_violations']}",
             "delta": tr(f"预期约 {bc['expected_violations']:.1f} 次",
                         f"~{bc['expected_violations']:.1f} expected"),
             "icon": "shield-alert",
             "help": tr("历史上账户实际亏损超过「当天 VaR 预测上限」的天数。",
                        "Number of historical days the account actually lost more than that "
                        "day's predicted VaR ceiling.")},
            {"label": tr("实际违约率", "Actual violation rate"), "value": f"{bc['violation_rate']:.2%}",
             "delta": tr(f"名义水平 {bc['expected_rate']:.0%}", f"Nominal level {bc['expected_rate']:.0%}"),
             "icon": "line-chart",
             "help": tr("实际违约次数 ÷ 观测天数，理论上应接近右边的名义水平"
                        "（如 95% VaR 对应 5%）。",
                        "Actual violations ÷ observed days; in theory this should be close to "
                        "the nominal level on the right (e.g. 95% VaR corresponds to 5%).")},
            {"label": "Kupiec p-value", "value": f"{kp['p_value']:.3f}",
             "delta": tr("> 0.05 视为通过", "> 0.05 = pass"),
             "icon": "circle-check" if passed else "circle-alert",
             "tone": "bid" if passed else "ask",
             "help": tr("统计检验得出的可信度分数：大于 0.05 说明「实际违约率」和「理论预期」"
                        "没有显著差异，模型历史上校准良好；小于 0.05 则说明可能失准。",
                        "A statistical confidence score: above 0.05 means the actual violation "
                        "rate isn't significantly different from the theoretical expectation, "
                        "so the model has been well-calibrated historically; below 0.05 "
                        "suggests it may be miscalibrated.")},
        ], columns=4)
        alert_row(
            tr(
                f"<strong>{label} 回测{'通过' if passed else '未通过'}</strong>："
                f"LR 统计量 {kp['lr_stat']:.2f}，p-value {kp['p_value']:.3f}"
                + ("，实际违约率与名义水平无显著差异，VaR 模型历史校准良好。" if passed
                   else "，实际违约率显著偏离名义水平，VaR 可能低估/高估了真实风险，"
                        "建议复核协方差估计方法或收益分布假设（如改用厚尾分布/EWMA）。"),
                f"<strong>{label} backtest {'passed' if passed else 'failed'}</strong>: "
                f"LR statistic {kp['lr_stat']:.2f}, p-value {kp['p_value']:.3f}"
                + (". The actual violation rate is not significantly different from the "
                   "nominal level; the VaR model has been well-calibrated historically."
                   if passed else
                   ". The actual violation rate deviates significantly from the nominal level "
                   "— VaR may be under- or overestimating real risk. Consider reviewing the "
                   "covariance estimation method or return-distribution assumptions (e.g. a "
                   "fat-tailed distribution or EWMA)."),
            ),
            level="ok" if passed else "danger",
        )
        if bc.get("recent_violation_dates"):
            st.caption(tr(f"最近违约日期：{'、'.join(bc['recent_violation_dates'])}",
                          f"Recent violation dates: {', '.join(bc['recent_violation_dates'])}"))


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


_SOURCE_BADGE = {"tushare": "✅ tushare", "akshare": "✅ akshare"}


def _render_holdings(report: dict):
    df = pd.DataFrame(report["holdings"])
    show = pd.DataFrame({
        tr("代码", "Ticker"): df["ts_code"], tr("名称", "Name"): df["name"],
        tr("行业", "Industry"): df["industry"],
        tr("股数", "Shares"): df["shares"].map(lambda x: f"{x:,.0f}"),
        tr("成本价", "Cost Price"): df["cost_price"].map(lambda x: f"{x:.2f}"),
        tr("现价", "Price"): df["price"].map(lambda x: f"{x:.2f}"),
        tr("市值", "Market Value"): df["market_value"].map(lambda x: f"{x:,.0f}"),
        tr("占账户比例", "Share of Account"): df.get("account_weight", df["weight"]).map(
            lambda x: f"{x:.2%}"),
        tr("浮动盈亏", "Unrealized P&L"): df["unrealized_pnl"].map(lambda x: f"{x:+,.0f}"),
        tr("浮盈比例", "Unrealized P&L %"): df["unrealized_pnl_pct"].map(lambda x: f"{x:+.2%}"),
        tr("风险贡献", "Risk Contribution"): df["shapley_vol"].map(lambda x: f"{x:.2%}"),
        tr("风险占比", "Risk Share"): df["shapley_share"].map(lambda x: f"{x:.1%}"),
        tr("数据源", "Data Source"): df.get("data_source", pd.Series(["tushare"] * len(df))).map(
            lambda s: _SOURCE_BADGE.get(s, tr("❌ 模拟数据", "❌ Simulated"))),
    })
    st.dataframe(show, hide_index=True, use_container_width=True)
    st.caption(tr(
        "「风险贡献/风险占比」= 这只股票对账户整体波动率的贡献大小与占比"
        "（贡献之和等于账户总波动率，权重高不代表风险占比一定高，还要看波动和相关性）；"
        "「数据源」标出这只股票的行情是否为 tushare/akshare 真实数据，"
        "❌ 模拟数据的标的相关风险数字仅供参考。",
        "\"Risk contribution / risk share\" measures how much each stock contributes to the "
        "account's overall volatility (contributions sum to total account volatility; a larger "
        "weight doesn't necessarily mean a larger risk share — volatility and correlation "
        "matter too). \"Data source\" flags whether a stock's prices are real tushare/akshare "
        "data; risk figures for ❌ simulated tickers are for reference only.",
    ))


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

    section_title(tr("95% 日 VaR 历史走势", "95% Daily VaR history"),
                  "risk_metrics_daily")
    try:
        hist = get("/risk/metrics/history", params={"metric": "var95_hist"})["history"]
        if len(hist) >= 2:
            df = pd.DataFrame(hist)
            fig = px.line(
                df, x="date", y="value",
                labels={"date": tr("日期", "Date"), "value": "VaR"},
            )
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


def _render_report_body(report: dict) -> None:
    """Render the report inside one replaceable host to avoid stale rerun tails."""
    source_labels = {
        "tushare": tr("tushare 真实行情", "Tushare live market data"),
        "akshare": tr("akshare 真实行情（前复权）", "AkShare live market data (forward-adjusted)"),
    }
    source_label = source_labels.get(
        report["data_source"], tr("模拟数据（真实数据源均不可用）",
                                  "Simulated data (live sources unavailable)"))
    real_weight = report.get("data_quality", {}).get("real_data_weight", 1.0)

    holdings = report.get("holdings") or []
    top_risk = sorted(
        holdings,
        key=lambda h: float(h.get("shapley_share") or 0),
        reverse=True,
    )[:5]
    set_agent_context({
        "page": "risk_management",
        "as_of": report.get("as_of"),
        "n_holdings": len(holdings),
        "nav": (report.get("account") or {}).get("nav"),
        "var95": ((report.get("primary_risk_estimate") or {}).get("95") or {}).get("var"),
        "max_drawdown": (report.get("summary") or {}).get("max_drawdown"),
        "focus_symbol": (top_risk[0].get("ts_code") if top_risk else None),
        "holdings": [
            {
                "ts_code": h.get("ts_code"),
                "name": h.get("name"),
                "account_weight": h.get("account_weight"),
                "shapley_share": h.get("shapley_share"),
            }
            for h in holdings[:12]
        ],
        "top_risk_contributors": [
            {
                "ts_code": h.get("ts_code"),
                "name": h.get("name"),
                "shapley_share": h.get("shapley_share"),
            }
            for h in top_risk
        ],
    })

    _alert_notify_key = f"_fs_pet_risk_notified::{report.get('as_of')}"
    alerts = report.get("alerts") or []
    risk_level = (report.get("risk_assessment") or {}).get("level")
    if alerts and risk_level in {"high", "very_high"} and not st.session_state.get(_alert_notify_key):
        st.session_state[_alert_notify_key] = True
        notify_pet(
            tr(
                f"你的组合风险偏高（{risk_level}），有 {len(alerts)} 条告警，要我帮你看看吗？",
                f"Portfolio risk is {risk_level} with {len(alerts)} alert(s) — want a quick look?",
            ),
            mood="surprised",
        )

    ticker_bar([
        (tr("数据截止", "AS OF"), report["as_of"]),
        (tr("行情", "SOURCE"), source_label),
        (tr("真实数据占比", "REAL DATA"), f"{real_weight:.0%}"),
        (tr("观测窗口", "OBS"), f"{report['n_obs']}d"),
        (tr("协方差方法", "COV"), _cov_label(report["cov_method"])),
    ])
    if report["data_source"] == "synthetic":
        alert_row(tr(
            "<strong>当前使用模拟行情。</strong>以下数字只适合演示功能，不应用于真实投资决策。配置 Tushare 或可用的 AkShare 数据后再作正式评估。",
            "<strong>Simulated market data is in use.</strong> The figures below demonstrate the feature only and should not guide real investment decisions. Configure Tushare or available AkShare data for a real assessment.",
        ), level="warn")

    _render_data_quality_warning(report)
    _render_diagnosis(report)
    _render_summary(report)
    _render_simple_report(report)

    with st.expander(tr("查看详细分析与全部数据", "View detailed analysis and all data")):
        detail_tabs = st.tabs([
            tr("风险来源", "Risk drivers"),
            tr("历史与压力测试", "History & stress"),
            tr("因子与风险归因", "Factors & attribution"),
            tr("指标与持仓明细", "Metrics & holdings"),
        ])
        with detail_tabs[0]:
            _render_risk_drivers(report)
            section_title(
                tr("哪些持仓的风险贡献高于资金占比？",
                   "Which holdings contribute more risk than capital?"),
                tr("优先检查风险影响偏高的持仓", "REVIEW DISPROPORTIONATE RISK FIRST"),
            )
            _render_investor_sources(report)
        with detail_tabs[1]:
            _render_curves(report)
            _render_investor_stress(report)
            _render_backtest(report)
        with detail_tabs[2]:
            _render_exposures(report)
            _render_shapley(report)
        with detail_tabs[3]:
            _render_account(report)
            section_title(tr("多方法 VaR / CVaR 交叉检查",
                             "Multi-method VaR / CVaR cross-check"))
            _render_var_table(report)
            _render_alerts(report)
            section_title(tr("持仓明细", "Holding details"), "POSITION BOOK")
            _render_holdings(report)
            _render_history()


def render(role: str | None = None):
    """渲染统一风险页；保留 role 参数以兼容旧版 Panel 路由。"""
    step = st.session_state.setdefault(_RISK_STEP_KEY, _STEP_HOLDINGS)
    if step not in {_STEP_HOLDINGS, _STEP_REPORT}:
        step = _STEP_HOLDINGS
        st.session_state[_RISK_STEP_KEY] = step

    page_header(
        tr("给你的持仓做一次风险体检", "Run a risk check on your holdings"),
        tr("输入股票和持有数量，看懂可能亏多少、风险来自哪里，以及应先关注什么。",
           "Enter your stocks and quantities to understand potential losses, where risk comes from, and what to review first."),
        eyebrow=tr("持仓 → 分析 → 行动", "HOLDINGS → ANALYSIS → ACTION"),
        icon="shield-alert",
        status=(tr("等待确认持仓", "AWAITING HOLDINGS")
                if step == _STEP_HOLDINGS else tr("风险报告", "RISK REPORT")),
    )

    if step == _STEP_HOLDINGS:
        try:
            if _portfolio_editor():
                st.rerun()
        except ApiError as exc:
            empty_state(tr("无法读取持仓", "Unable to load holdings"), str(exc), icon="circle-alert")
        except Exception as exc:
            empty_state(
                tr("无法连接风险分析服务", "Unable to connect to risk analysis"),
                tr(f"请确认 FastAPI 已启动（uvicorn backend.main:app）。{exc}",
                   f"Confirm that FastAPI is running (uvicorn backend.main:app). {exc}"),
                icon="circle-alert",
            )
        return

    try:
        refresh_requested = _render_report_controls()
    except ApiError as exc:
        empty_state(tr("无法读取持仓", "Unable to load holdings"), str(exc), icon="circle-alert")
        return
    except Exception as exc:
        empty_state(
            tr("无法连接风险分析服务", "Unable to connect to risk analysis"),
            tr(f"请确认 FastAPI 已启动（uvicorn backend.main:app）。{exc}",
               f"Confirm that FastAPI is running (uvicorn backend.main:app). {exc}"),
            icon="circle-alert",
        )
        return

    if st.session_state.pop(_RISK_FLASH_KEY, False):
        st.toast(tr("持仓已保存，正在生成风险报告", "Holdings saved. Generating the risk report."),
                 icon="✅")

    cov_method = "ledoit_wolf"
    if refresh_requested:
        st.cache_data.clear()

    report_host = st.empty()
    report_host.empty()
    try:
        with st.spinner(tr("正在分析你的持仓：估算下行损失、集中度与压力情景…",
                           "Analyzing downside loss, concentration, and stress scenarios…")):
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

    with report_host.container():
        _render_report_body(report)
