"""其他六个模块的框架页面（调用后端桩接口，展示写死的示例数据）。"""
import pandas as pd
import plotly.express as px
import streamlit as st

from frontend.api_client import ApiError, get, post
from frontend.i18n import tr
from frontend.ui import (
    alert_row,
    empty_state,
    metric_grid,
    page_header,
    plotly_layout,
    section_title,
    show_plotly,
)
from frontend.ui.components import PLOTLY_COLORS


def _stub_banner():
    alert_row(
        tr("该模块尚未实现，以下为示例数据框架页。",
           "This module is not implemented yet; the page below uses demo data."),
        level="warn", icon="circle-alert",
    )


def market_overview():
    page_header(
        tr("市场概览", "Market Overview"),
        tr("指数、情绪与板块轮动的一屏快照。",
           "A one-screen view of indices, sentiment, and sector rotation."),
        eyebrow="Panel · Market",
        icon="layout-dashboard",
        status="MARKET TAPE",
    )
    _stub_banner()
    try:
        data = get("/market/overview")
    except Exception as exc:
        empty_state(tr("后端未启动或接口异常", "Backend unavailable"), str(exc), icon="circle-alert")
        return

    cards = []
    for idx in data["indices"]:
        chg = idx["change_pct"]
        cards.append({
            "label": idx["name"],
            "value": f"{idx['value']:,.1f}",
            "delta": f"{chg:+.2f}%",
            "delta_tone": "up" if chg >= 0 else "down",
            "tone": "bid" if chg >= 0 else "ask",
            "icon": "line-chart",
        })
    cards.append({
        "label": tr("市场情绪指数", "Market Sentiment"),
        "value": f"{data['sentiment_index']}/100",
        "icon": "activity",
        "tone": "signal",
    })
    metric_grid(cards, columns=min(4, len(cards)))

    section_title(tr("行业板块涨跌", "Sector Performance"), "SECTOR ROTATION")
    df = pd.DataFrame(data["sector_rotation"])
    fig = px.bar(
        df, x="sector", y="change_pct", title=tr("行业板块涨跌", "Sector Performance"),
        labels={"sector": tr("板块", "Sector"), "change_pct": tr("涨跌幅 %", "Change %")},
        color="change_pct",
        color_continuous_scale=[
            PLOTLY_COLORS["ask"], PLOTLY_COLORS["grid"], PLOTLY_COLORS["bid"],
        ],
    )
    fig.update_layout(**plotly_layout(height=380))
    show_plotly(fig)


def simulator():
    page_header(
        tr("策略模拟器", "Strategy Simulator"),
        tr("快速假设：Top-K、持有天数与调仓频率。",
           "Test assumptions for Top-K, holding period, and rebalance frequency."),
        eyebrow="Panel · Simulator",
        icon="cpu",
        status="SANDBOX",
    )
    _stub_banner()
    with st.form("sim_form"):
        c1, c2, c3 = st.columns(3)
        top_k = c1.number_input("Top-K", 1, 50, 10)
        hold = c2.number_input(tr("持有天数", "Holding Days"), 1, 60, 5)
        reb = c3.selectbox(tr("调仓频率", "Rebalance Frequency"), ["daily", "weekly", "monthly"], index=1)
        submitted = st.form_submit_button(tr("运行回测", "Run Backtest"))
    if submitted:
        try:
            res = post(
                "/simulator/backtest",
                json={"top_k": int(top_k), "hold_days": int(hold), "rebalance": reb},
            )
            m = res["metrics"]
            metric_grid([
                {"label": tr("年化收益（示例）", "Annual Return (demo)"), "value": f"{m['annual_return']:.1%}",
                 "icon": "trending-up", "tone": "bid"},
                {"label": tr("Sharpe（示例）", "Sharpe (demo)"), "value": f"{m['sharpe']:.2f}",
                 "icon": "activity", "tone": "signal"},
                {"label": tr("最大回撤（示例）", "Max Drawdown (demo)"), "value": f"{m['max_drawdown']:.1%}",
                 "icon": "shield-alert", "tone": "ask"},
            ])
            st.caption(res["message"])
        except ApiError as exc:
            st.error(str(exc))


def model_registry():
    page_header(
        tr("模型管理 / 注册", "Model Registry"),
        tr("已训练模型清单与当前部署指针。",
           "Inventory of trained models and the active deployment pointer."),
        eyebrow="Panel · Registry",
        icon="briefcase",
        status="REGISTRY",
    )
    try:
        data = get("/models")
        models = data.get("models") or []
        if not models:
            empty_state(
                tr("尚无已注册模型", "No registered models"),
                tr("请先在「模型实验室」训练。", "Train at least one model in Model Lab first."),
                icon="cpu",
            )
            return
        metric_grid([
            {"label": tr("模型数量", "Models"), "value": str(len(models)),
             "icon": "cpu", "tone": "signal"},
            {"label": tr("当前部署", "Active Deployment"),
             "value": str(data.get("active") or tr("无", "None")),
             "icon": "zap", "tone": "bid" if data.get("active") else ""},
        ])
        df = pd.DataFrame(models)
        cols = [c for c in [
            "model_id", "type", "backend", "ic", "rank_ic", "trained_at", "status",
        ] if c in df.columns]
        view = df[cols].rename(columns={
            "model_id": tr("模型ID", "Model ID"), "type": tr("类型", "Type"),
            "backend": tr("后端", "Backend"), "ic": "IC", "rank_ic": "RankIC",
            "trained_at": tr("训练时间", "Trained At"), "status": tr("状态", "Status"),
        })
        st.dataframe(view, hide_index=True, use_container_width=True)
    except Exception as exc:
        empty_state(tr("后端未启动或接口异常", "Backend unavailable"), str(exc), icon="circle-alert")


def ai_analyst():
    page_header(
        tr("AI 分析师", "AI Analyst"),
        tr("用自然语言追问推荐、风险与持仓逻辑。",
           "Ask follow-up questions about recommendations, risk, and portfolio logic."),
        eyebrow="Panel · AI Desk",
        icon="bot",
        status="CHAT",
    )
    _stub_banner()
    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []
    for role, msg in st.session_state.chat_history:
        st.chat_message(role).write(msg)
    if question := st.chat_input(tr("例如：为什么今天推荐贵州茅台？",
                                    "For example: Why is Kweichow Moutai recommended today?")):
        st.session_state.chat_history.append(("user", question))
        st.chat_message("user").write(question)
        try:
            res = post("/ai/chat", json={"question": question})
            answer = res["answer"]
        except Exception as exc:
            answer = tr(f"后端未启动或接口异常：{exc}", f"Backend unavailable: {exc}")
        st.session_state.chat_history.append(("assistant", answer))
        st.chat_message("assistant").write(answer)
