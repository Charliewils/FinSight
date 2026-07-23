"""每日 Alpha 推荐（接真实预测服务）。"""
import pandas as pd
import plotly.express as px
import streamlit as st

from frontend.api_client import get
from frontend.ui import (
    empty_state,
    metric_grid,
    page_header,
    plotly_layout,
    section_title,
    show_plotly,
    ticker_bar,
)
from frontend.ui.components import PLOTLY_COLORS


def render():
    page_header(
        "每日 Alpha 推荐",
        "按模型分数排序的跨日 Alpha 候选池。",
        eyebrow="Panel · Alpha Desk",
        icon="zap",
        status="ALPHA FEED",
    )
    top_k = st.number_input("Top-K", 5, 50, 15, 1)
    try:
        data = get(f"/alpha/daily_picks?top_k={top_k}")
    except Exception as exc:
        empty_state(
            "获取推荐失败",
            f"{exc} — 请先执行 fetch_universe → train_lgbm。",
            icon="circle-alert",
        )
        return

    if data.get("stub"):
        st.warning("仍为示例数据")

    ticker_bar([
        ("DATE", str(data.get("date") or "—")),
        ("MODEL", str(data.get("model_id") or "—")),
        ("BACKEND", str(data.get("backend") or "—")),
        ("UNIVERSE", f"{data.get('n_universe', 0)}"),
    ])

    df = pd.DataFrame(data["picks"])
    if df.empty:
        empty_state("无推荐结果", "调整 Top-K 或重新训练模型后再试。", icon="sparkles")
        return

    top = df.iloc[0]
    metric_grid([
        {"label": "Top Pick", "value": str(top.get("name", top.get("ts_code", "—"))),
         "delta": str(top.get("ts_code", "")), "icon": "trending-up", "tone": "bid"},
        {"label": "预测 5 日收益", "value": f"{float(top.get('pred_return_5d', 0)):.2%}",
         "icon": "line-chart", "tone": "signal"},
        {"label": "α 分数", "value": f"{float(top.get('alpha_score', 0)):.3f}",
         "icon": "activity", "tone": ""},
        {"label": "置信度", "value": f"{float(top.get('confidence', 0)):.0%}",
         "icon": "radar", "tone": "signal"},
    ])

    view = df.rename(columns={
        "ts_code": "代码", "name": "名称", "pred_return_5d": "预测5日收益(映射)",
        "alpha_score": "α分数", "rank_pct": "排名分位", "confidence": "置信度",
    })
    chart_df = df.head(min(12, len(df))).copy()
    if "alpha_score" in chart_df.columns and "name" in chart_df.columns:
        fig = px.bar(
            chart_df.sort_values("alpha_score"),
            x="alpha_score", y="name", orientation="h",
            title="α 分数排行",
            labels={"alpha_score": "α 分数", "name": "股票"},
        )
        fig.update_traces(marker_color=PLOTLY_COLORS["primary"])
        fig.update_layout(**plotly_layout(height=360, yaxis=dict(
            gridcolor=PLOTLY_COLORS["grid"],
            tickfont=dict(family="Inter, sans-serif", size=11),
        )))
        show_plotly(fig)

    section_title("候选列表", f"TOP {len(view)}")
    st.caption(
        "「预测5日收益」由排名分位线性映射到约 ±3%，不是模型直接回归出的绝对收益；"
        "α 分数才是 LightGBM 原始输出。树模型常把特征相近的股票打到同一叶子，"
        "因此 Top 区可能出现相同 α 分数（并列）。"
    )
    view["α分数"] = view["α分数"].map(lambda x: f"{float(x):.6f}")
    view["预测5日收益(映射)"] = view["预测5日收益(映射)"].map(lambda x: f"{float(x):.2%}")
    view["排名分位"] = view["排名分位"].map(lambda x: f"{float(x):.2%}")
    view["置信度"] = view["置信度"].map(lambda x: f"{float(x):.0%}")
    st.dataframe(view, hide_index=True, use_container_width=True)

    section_title("特征贡献解释", "FEATURE ATTRIBUTION")
    code = st.selectbox("选择股票查看主导特征", df["ts_code"].tolist())
    if code:
        try:
            exp = get(f"/alpha/explain/{code}")
            edf = pd.DataFrame(exp["features"]).rename(columns={
                "name": "特征", "value": "特征值", "importance": "全局重要性",
                "contribution": "贡献度",
            })
            st.dataframe(edf, hide_index=True, use_container_width=True)
        except Exception as exc:
            st.caption(f"解释暂不可用：{exc}")
