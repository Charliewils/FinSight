"""其他六个模块的框架页面（调用后端桩接口，展示写死的示例数据）。"""
import pandas as pd
import plotly.express as px
import streamlit as st

from frontend.api_client import ApiError, get, post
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
    alert_row("该模块尚未实现，以下为示例数据框架页。", level="warn", icon="circle-alert")


def market_overview():
    page_header(
        "市场概览",
        "指数、情绪与板块轮动的一屏快照。",
        eyebrow="Panel · Market",
        icon="layout-dashboard",
        status="MARKET TAPE",
    )
    _stub_banner()
    try:
        data = get("/market/overview")
    except Exception as exc:
        empty_state("后端未启动或接口异常", str(exc), icon="circle-alert")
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
        "label": "市场情绪指数",
        "value": f"{data['sentiment_index']}/100",
        "icon": "activity",
        "tone": "signal",
    })
    metric_grid(cards, columns=min(4, len(cards)))

    section_title("行业板块涨跌", "SECTOR ROTATION")
    df = pd.DataFrame(data["sector_rotation"])
    fig = px.bar(
        df, x="sector", y="change_pct", title="行业板块涨跌",
        labels={"sector": "板块", "change_pct": "涨跌幅 %"},
        color="change_pct",
        color_continuous_scale=[
            PLOTLY_COLORS["ask"], PLOTLY_COLORS["grid"], PLOTLY_COLORS["bid"],
        ],
    )
    fig.update_layout(**plotly_layout(height=380))
    show_plotly(fig)


def simulator():
    page_header(
        "策略模拟器",
        "快速假设：Top-K、持有天数与调仓频率。",
        eyebrow="Panel · Simulator",
        icon="cpu",
        status="SANDBOX",
    )
    _stub_banner()
    with st.form("sim_form"):
        c1, c2, c3 = st.columns(3)
        top_k = c1.number_input("Top-K", 1, 50, 10)
        hold = c2.number_input("持有天数", 1, 60, 5)
        reb = c3.selectbox("调仓频率", ["daily", "weekly", "monthly"], index=1)
        submitted = st.form_submit_button("运行回测")
    if submitted:
        try:
            res = post(
                "/simulator/backtest",
                json={"top_k": int(top_k), "hold_days": int(hold), "rebalance": reb},
            )
            m = res["metrics"]
            metric_grid([
                {"label": "年化收益（示例）", "value": f"{m['annual_return']:.1%}",
                 "icon": "trending-up", "tone": "bid"},
                {"label": "Sharpe（示例）", "value": f"{m['sharpe']:.2f}",
                 "icon": "activity", "tone": "signal"},
                {"label": "最大回撤（示例）", "value": f"{m['max_drawdown']:.1%}",
                 "icon": "shield-alert", "tone": "ask"},
            ])
            st.caption(res["message"])
        except ApiError as exc:
            st.error(str(exc))


def model_registry():
    page_header(
        "模型管理 / 注册",
        "已训练模型清单与当前部署指针。",
        eyebrow="Panel · Registry",
        icon="briefcase",
        status="REGISTRY",
    )
    try:
        data = get("/models")
        models = data.get("models") or []
        if not models:
            empty_state(
                "尚无已注册模型",
                "请先在「模型实验室」训练。",
                icon="cpu",
            )
            return
        metric_grid([
            {"label": "模型数量", "value": str(len(models)),
             "icon": "cpu", "tone": "signal"},
            {"label": "当前部署", "value": str(data.get("active") or "无"),
             "icon": "zap", "tone": "bid" if data.get("active") else ""},
        ])
        df = pd.DataFrame(models)
        cols = [c for c in [
            "model_id", "type", "backend", "ic", "rank_ic", "trained_at", "status",
        ] if c in df.columns]
        view = df[cols].rename(columns={
            "model_id": "模型ID", "type": "类型", "backend": "后端",
            "ic": "IC", "rank_ic": "RankIC", "trained_at": "训练时间", "status": "状态",
        })
        st.dataframe(view, hide_index=True, use_container_width=True)
    except Exception as exc:
        empty_state("后端未启动或接口异常", str(exc), icon="circle-alert")


def ai_analyst():
    page_header(
        "AI 分析师",
        "用自然语言追问推荐、风险与持仓逻辑。",
        eyebrow="Panel · AI Desk",
        icon="bot",
        status="CHAT",
    )
    _stub_banner()
    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []
    for role, msg in st.session_state.chat_history:
        st.chat_message(role).write(msg)
    if question := st.chat_input("例如：为什么今天推荐贵州茅台？"):
        st.session_state.chat_history.append(("user", question))
        st.chat_message("user").write(question)
        try:
            res = post("/ai/chat", json={"question": question})
            answer = res["answer"]
        except Exception as exc:
            answer = f"后端未启动或接口异常：{exc}"
        st.session_state.chat_history.append(("assistant", answer))
        st.chat_message("assistant").write(answer)
