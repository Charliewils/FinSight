"""每日 Alpha 推荐（接真实预测服务）。"""
import pandas as pd
import plotly.express as px
import streamlit as st

from frontend.api_client import get
from frontend.i18n import tr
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
        tr("每日 Alpha 推荐", "Daily Alpha Picks"),
        tr("按模型分数排序的跨日 Alpha 候选池。",
           "A cross-day Alpha candidate pool ranked by model score."),
        eyebrow="Panel · Alpha Desk",
        icon="zap",
        status=tr("ALPHA 数据", "ALPHA FEED"),
    )
    top_k = st.number_input("Top-K", 5, 50, 15, 1)
    try:
        data = get(f"/alpha/daily_picks?top_k={top_k}")
    except Exception as exc:
        empty_state(
            tr("获取推荐失败", "Unable to load recommendations"),
            tr(f"{exc} — 请先执行 fetch_universe → train_lgbm。",
               f"{exc} — Run fetch_universe → train_lgbm first."),
            icon="circle-alert",
        )
        return

    if data.get("stub"):
        st.warning(tr("仍为示例数据", "Demo data is still in use"))

    ticker_bar([
        ("DATE", str(data.get("date") or "—")),
        ("MODEL", str(data.get("model_id") or "—")),
        ("BACKEND", str(data.get("backend") or "—")),
        ("UNIVERSE", f"{data.get('n_universe', 0)}"),
    ])

    df = pd.DataFrame(data["picks"])
    if df.empty:
        empty_state(
            tr("无推荐结果", "No recommendations"),
            tr("调整 Top-K 或重新训练模型后再试。",
               "Adjust Top-K or retrain the model, then try again."),
            icon="sparkles",
        )
        return

    top = df.iloc[0]
    metric_grid([
        {"label": "Top Pick", "value": str(top.get("name", top.get("ts_code", "—"))),
         "delta": str(top.get("ts_code", "")), "icon": "trending-up", "tone": "bid"},
        {"label": tr("预测 5 日收益", "Predicted 5D Return"), "value": f"{float(top.get('pred_return_5d', 0)):.2%}",
         "icon": "line-chart", "tone": "signal"},
        {"label": tr("α 分数", "Alpha Score"), "value": f"{float(top.get('alpha_score', 0)):.3f}",
         "icon": "activity", "tone": ""},
        {"label": tr("置信度", "Confidence"), "value": f"{float(top.get('confidence', 0)):.0%}",
         "icon": "radar", "tone": "signal"},
    ])

    labels = {
        "ts_code": tr("代码", "Ticker"),
        "name": tr("名称", "Name"),
        "pred_return_5d": tr("预测5日收益(映射)", "Predicted 5D Return (mapped)"),
        "alpha_score": tr("α分数", "Alpha Score"),
        "rank_pct": tr("排名分位", "Rank Percentile"),
        "confidence": tr("置信度", "Confidence"),
    }
    view = df.rename(columns=labels)
    chart_df = df.head(min(12, len(df))).copy()
    if "alpha_score" in chart_df.columns and "name" in chart_df.columns:
        fig = px.bar(
            chart_df.sort_values("alpha_score"),
            x="alpha_score", y="name", orientation="h",
            title=tr("α 分数排行", "Alpha Score Ranking"),
            labels={"alpha_score": tr("α 分数", "Alpha Score"),
                    "name": tr("股票", "Stock")},
        )
        fig.update_traces(marker_color=PLOTLY_COLORS["primary"])
        fig.update_layout(**plotly_layout(height=360, yaxis=dict(
            gridcolor=PLOTLY_COLORS["grid"],
            tickfont=dict(family="Inter, sans-serif", size=11),
        )))
        show_plotly(fig)

    section_title(tr("候选列表", "Candidate List"), f"TOP {len(view)}")
    st.caption(tr(
        "「预测5日收益」由排名分位线性映射到约 ±3%，不是模型直接回归出的绝对收益；"
        "α 分数才是 LightGBM 原始输出。树模型常把特征相近的股票打到同一叶子，"
        "因此 Top 区可能出现相同 α 分数（并列）。",
        "\"Predicted 5D Return\" is a linear mapping of the rank percentile to roughly "
        "±3%, not a direct regression output; the Alpha Score is LightGBM's raw output. "
        "Tree models often assign similar-feature stocks to the same leaf, so top-ranked "
        "stocks may share identical Alpha Scores (ties).",
    ))
    view[labels["alpha_score"]] = view[labels["alpha_score"]].map(lambda x: f"{float(x):.6f}")
    view[labels["pred_return_5d"]] = view[labels["pred_return_5d"]].map(lambda x: f"{float(x):.2%}")
    view[labels["rank_pct"]] = view[labels["rank_pct"]].map(lambda x: f"{float(x):.2%}")
    view[labels["confidence"]] = view[labels["confidence"]].map(lambda x: f"{float(x):.0%}")
    st.dataframe(view, hide_index=True, use_container_width=True)

    section_title(tr("特征贡献解释", "Feature Attribution"), "FEATURE ATTRIBUTION")
    code = st.selectbox(tr("选择股票查看主导特征", "Select a stock to inspect its leading features"), df["ts_code"].tolist())
    if code:
        try:
            exp = get(f"/alpha/explain/{code}")
            edf = pd.DataFrame(exp["features"]).rename(columns={
                "name": tr("特征", "Feature"), "value": tr("特征值", "Value"),
                "importance": tr("全局重要性", "Global Importance"),
                "contribution": tr("贡献度", "Contribution"),
            })
            st.dataframe(edf, hide_index=True, use_container_width=True)
        except Exception as exc:
            st.caption(tr(f"解释暂不可用：{exc}", f"Explanation is unavailable: {exc}"))
