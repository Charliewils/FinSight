"""模型实验室：统一数据口径下训练并比较独立模型。"""
from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from frontend.api_client import ApiError, get, post
from frontend.i18n import tr
from frontend.ui import (
    PLOTLY_COLORS,
    alert_row,
    empty_state,
    metric_grid,
    page_header,
    plotly_layout,
    section_title,
    show_plotly,
    ticker_bar,
)


_MODEL_LABELS = {
    "ridge": "Ridge",
    "random_forest": "Random Forest",
    "lightgbm": "LightGBM",
    "lite_rank": "LiteRank",
    "master_lite": "MASTER-Lite",
    "custom": "FinSight 自研模型",
}

_ROLE_LABELS = {
    "linear_baseline": ("线性基线", "Linear baseline"),
    "bagging_baseline": ("Bagging 基线", "Bagging baseline"),
    "strong_tabular_baseline": ("强表格基线", "Strong tabular baseline"),
    "lightweight_ranker": ("轻量排序模型", "Lightweight ranker"),
    "advanced_model": ("深度时序模型", "Deep temporal model"),
    "reserved": ("结构预留", "Reserved"),
}

_STATUS_LABELS = {
    "idle": ("等待启动", "Idle"),
    "running": ("正在运行", "Running"),
    "done": ("运行完成", "Completed"),
    "error": ("运行失败", "Failed"),
}

def _model_label(value: str) -> str:
    if value == "custom":
        return tr("FinSight 自研模型", "FinSight Custom Model")
    return _MODEL_LABELS.get(value, value)


def _role_label(value: str) -> str:
    zh, en = _ROLE_LABELS.get(value, (value, value))
    return tr(zh, en)


def _status_label(value: str) -> str:
    zh, en = _STATUS_LABELS.get(value, (value, value))
    return tr(zh, en)


def _radar_metrics() -> tuple[str, ...]:
    return ("IC", "ICIR", "RankIC", "RankICIR", "Precision@K",
            tr("Top-K 平均收益", "Top-K Mean Return"))


def _ranking_metrics() -> tuple[str, ...]:
    return ("RankICIR", "RankIC", "ICIR", "IC", "Precision@K", "NDCG@K",
            tr("Top-K 平均收益", "Top-K Mean Return"),
            tr("头尾收益差", "Top-Bottom Spread"))


def _format_comparison(rows: list[dict]) -> pd.DataFrame:
    frame = pd.DataFrame(rows)
    if frame.empty:
        return frame
    frame["model_name"] = frame["model_name"].map(_model_label)
    columns = [column for column in [
        "model_name",
        "ic",
        "icir",
        "rank_ic",
        "rank_icir",
        "ic_positive_ratio",
        "rank_ic_positive_ratio",
        "precision_at_k",
        "ndcg_at_k",
        "top_k_mean_return",
        "top_bottom_spread",
        "train_seconds",
        "inference_seconds",
        "n_test",
    ] if column in frame.columns]
    return frame[columns].rename(columns={
        "model_name": tr("模型", "Model"),
        "ic": "IC",
        "icir": "ICIR",
        "rank_ic": "RankIC",
        "rank_icir": "RankICIR",
        "ic_positive_ratio": tr("IC 正向比例", "IC Positive Ratio"),
        "rank_ic_positive_ratio": tr("RankIC 正向比例", "RankIC Positive Ratio"),
        "precision_at_k": "Precision@K",
        "ndcg_at_k": "NDCG@K",
        "top_k_mean_return": tr("Top-K 平均收益", "Top-K Mean Return"),
        "top_bottom_spread": tr("头尾收益差", "Top-Bottom Spread"),
        "train_seconds": tr("训练秒数", "Training Seconds"),
        "inference_seconds": tr("推理秒数", "Inference Seconds"),
        "n_test": tr("测试样本", "Test Samples"),
    })


def _candidate_table(candidates: list[dict]) -> pd.DataFrame:
    frame = pd.DataFrame(candidates)
    if frame.empty:
        return frame
    frame["name"] = frame["name"].map(_model_label)
    frame["role"] = frame["role"].map(_role_label)
    frame["available"] = frame["available"].map(
        {True: tr("可运行", "Available"), False: tr("暂未实现", "Not Implemented")}
    )
    return frame.rename(columns={
        "name": tr("模型", "Model"),
        "role": tr("定位", "Role"),
        "available": tr("状态", "Status"),
    })[[tr("模型", "Model"), tr("定位", "Role"), tr("状态", "Status")]]


def _radar_scores(comparison: pd.DataFrame, metrics: list[str]) -> pd.DataFrame:
    """把不同量纲指标映射为本批模型内 0~1 相对得分。"""
    scores = pd.DataFrame(index=comparison.index)
    for metric in metrics:
        values = pd.to_numeric(comparison[metric], errors="coerce")
        finite = values.dropna()
        if finite.empty:
            scores[metric] = 0.0
            continue
        low, high = finite.min(), finite.max()
        if high == low:
            scores[metric] = 0.5
        else:
            scores[metric] = (values - low) / (high - low)
        scores[metric] = scores[metric].fillna(0.0).clip(0.0, 1.0)
    return scores


def _render_radar_chart(comparison: pd.DataFrame) -> None:
    metrics = [metric for metric in _radar_metrics() if metric in comparison.columns]
    if len(metrics) < 3:
        return

    scores = _radar_scores(comparison, metrics)
    palette = [
        (PLOTLY_COLORS["primary"], "rgba(37, 99, 235, 0.12)"),
        (PLOTLY_COLORS["bid"], "rgba(22, 163, 74, 0.10)"),
        ("#8B5CF6", "rgba(139, 92, 246, 0.10)"),
        ("#F59E0B", "rgba(245, 158, 11, 0.10)"),
        ("#0891B2", "rgba(8, 145, 178, 0.10)"),
    ]
    figure = go.Figure()
    closed_metrics = [*metrics, metrics[0]]
    for position, (_, row) in enumerate(comparison.iterrows()):
        line_color, fill_color = palette[position % len(palette)]
        relative = [*scores.loc[row.name, metrics].tolist(), scores.loc[row.name, metrics[0]]]
        raw = [
            *pd.to_numeric(row[metrics], errors="coerce").fillna(0.0).tolist(),
            float(pd.to_numeric(pd.Series([row[metrics[0]]]), errors="coerce").fillna(0.0).iloc[0]),
        ]
        figure.add_trace(go.Scatterpolar(
            r=relative,
            theta=closed_metrics,
            customdata=raw,
            name=str(row[tr("模型", "Model")]),
            mode="lines+markers",
            fill="toself",
            fillcolor=fill_color,
            line=dict(color=line_color, width=2),
            marker=dict(size=6),
            hovertemplate=(
                tr("%{theta}<br>相对得分 %{r:.0%}<br>原始值 %{customdata:.4f}",
                   "%{theta}<br>Relative score %{r:.0%}<br>Raw value %{customdata:.4f}") +
                "<extra>%{fullData.name}</extra>"
            ),
        ))

    figure.update_layout(**plotly_layout(
        height=430,
        hovermode="closest",
        title=tr("综合指标雷达", "Multi-Metric Radar"),
        margin=dict(t=72, b=40, l=54, r=54),
        polar=dict(
            bgcolor=PLOTLY_COLORS["bg"],
            radialaxis=dict(
                visible=True,
                range=[0, 1],
                tickformat=".0%",
                gridcolor=PLOTLY_COLORS["grid"],
                linecolor=PLOTLY_COLORS["grid"],
            ),
            angularaxis=dict(
                gridcolor=PLOTLY_COLORS["grid"],
                linecolor=PLOTLY_COLORS["grid"],
            ),
        ),
    ))
    show_plotly(figure)


def _render_metric_ranking(comparison: pd.DataFrame) -> None:
    options = [metric for metric in _ranking_metrics() if metric in comparison.columns]
    if not options:
        return
    metric = st.selectbox(
        tr("选择单项指标", "Select Metric"),
        options,
        help=tr("切换指标查看各模型在冻结测试集上的原始数值排名。",
                "Switch metrics to compare raw values on the frozen test set."),
        key="panel_model_ranking_metric",
    )
    model_col = tr("模型", "Model")
    ranking = comparison[[model_col, metric]].copy()
    ranking[metric] = pd.to_numeric(ranking[metric], errors="coerce").fillna(0.0)
    ranking = ranking.sort_values(metric, ascending=True)
    colors = [
        PLOTLY_COLORS["primary"] if value >= 0 else PLOTLY_COLORS["ask"]
        for value in ranking[metric]
    ]
    figure = go.Figure(go.Bar(
        x=ranking[metric],
        y=ranking[model_col],
        orientation="h",
        marker=dict(color=colors, line=dict(width=0)),
        text=ranking[metric],
        texttemplate="%{text:.3f}",
        textposition="outside",
        cliponaxis=False,
        hovertemplate=tr(f"模型 %{{y}}<br>{metric} %{{x:.4f}}<extra></extra>",
                         f"Model %{{y}}<br>{metric} %{{x:.4f}}<extra></extra>"),
    ))
    figure.update_layout(**plotly_layout(
        height=380,
        title=tr(f"{metric} 模型排名", f"{metric} Model Ranking"),
        margin=dict(t=58, b=36, l=110, r=42),
        showlegend=False,
    ))
    figure.update_xaxes(zeroline=True, zerolinewidth=1)
    show_plotly(figure)


def _render_setup(candidates: list[dict], status: dict) -> None:
    available = [item["name"] for item in candidates if item.get("available")]
    defaults = [
        name for name in (
            "ridge",
            "random_forest",
            "lightgbm",
            "lite_rank",
            "master_lite",
        )
        if name in available
    ]

    setup_column, status_column = st.columns([1.25, 1.0], gap="large")
    with setup_column:
        with st.container(border=True):
            section_title(tr("实验配置", "Experiment Setup"), "SAME DATA · SAME SPLIT")
            selected = st.multiselect(
                tr("选择独立比较的模型", "Select Models to Compare"),
                options=available,
                default=defaults,
                format_func=_model_label,
                help=tr("每个模型独立训练和排名，不进行分数融合。",
                        "Each model is trained and ranked independently; scores are not fused."),
            )
            c1, c2 = st.columns(2)
            max_stocks = c1.number_input(
                tr("股票池上限", "Stock Universe Limit"),
                min_value=5,
                max_value=50,
                value=50,
                step=5,
                help=tr("当前演示阶段固定使用沪深300前50只，避免继续下载全量股票。",
                        "The demo uses the first 50 CSI 300 stocks to avoid downloading the full universe."),
            )
            horizon = c2.number_input(
                tr("预测周期", "Prediction Horizon"), min_value=1, max_value=20, value=5,
                help=tr("单位为交易日。", "Measured in trading days."),
            )
            c3, c4 = st.columns(2)
            lookback = c3.number_input(
                tr("历史窗口", "Lookback Window"), min_value=2, max_value=60, value=8,
                help=tr("每条样本向后读取的交易日数量。",
                        "Number of historical trading days read for each sample."),
            )
            top_k = c4.number_input(
                tr("排名评价 K", "Ranking Evaluation K"), min_value=1, max_value=50, value=10
            )
            start_disabled = not selected or status.get("status") == "running"
            if st.button(
                tr("开始统一模型比较", "Start Unified Model Comparison"),
                type="primary",
                disabled=start_disabled,
                width="stretch",
            ):
                try:
                    post("/models/compare", json={
                        "models": selected,
                        "max_stocks": int(max_stocks),
                        "lookback": int(lookback),
                        "horizon": int(horizon),
                        "target": "excess_return",
                        "top_k": int(top_k),
                    })
                    st.success(tr("比较任务已启动。", "Comparison job started."))
                    st.rerun()
                except ApiError as exc:
                    st.error(str(exc))

    with status_column:
        with st.container(border=True):
            section_title(tr("运行状态", "Run Status"), "JOB MONITOR")
            state = status.get("status", "idle")
            state_label = _status_label(state)
            progress = float(status.get("progress") or 0.0)
            metric_grid([
                {
                    "label": tr("任务状态", "Job Status"),
                    "value": state_label,
                    "icon": "activity",
                    "tone": "bid" if state == "done" else "signal",
                },
                {
                    "label": tr("完成进度", "Progress"),
                    "value": f"{progress:.0%}",
                    "icon": "gauge",
                },
            ], columns=2)
            st.progress(progress)
            message = status.get("message") or tr("配置实验参数后即可开始。",
                                                   "Configure the experiment to begin.")
            st.caption(message)
            if st.button(tr("刷新任务状态", "Refresh Status"), width="stretch"):
                st.rerun()

            result = status.get("result") or {}
            errors = result.get("errors") or {}
            for model_name, error_message in errors.items():
                st.warning(f"{_model_label(model_name)}: {error_message}")

    section_title(tr("模型矩阵", "Model Matrix"), "INDEPENDENT CANDIDATES")
    model_col, role_col, status_col = tr("模型", "Model"), tr("定位", "Role"), tr("状态", "Status")
    st.dataframe(
        _candidate_table(candidates),
        hide_index=True,
        width="stretch",
        column_config={
            model_col: st.column_config.TextColumn(width="medium"),
            role_col: st.column_config.TextColumn(width="large"),
            status_col: st.column_config.TextColumn(width="small"),
        },
    )


def _render_results(status: dict) -> None:
    result = status.get("result") or {}
    comparison = _format_comparison(result.get("comparison") or [])
    if comparison.empty:
        empty_state(
            tr("尚无统一比较结果", "No unified comparison yet"),
            tr("先在“实验配置”中选择模型并启动任务。训练完成后，此处会显示 IC、RankIC、RankICIR 和效率对比。",
               "Select models in Experiment Setup and start the job. IC, RankIC, RankICIR, and efficiency metrics will appear here."),
            icon="bar-chart-3",
        )
        return

    best = comparison.iloc[0]
    model_col = tr("模型", "Model")
    metric_grid([
        {"label": tr("完成模型", "Completed Models"), "value": str(len(comparison)), "icon": "cpu"},
        {
            "label": tr("RankIC 第一", "Best RankIC"),
            "value": str(best[model_col]),
            "icon": "trophy",
            "tone": "bid",
        },
        {"label": "Best RankIC", "value": f"{best['RankIC']:.2%}", "icon": "activity"},
        {"label": "Best RankICIR", "value": f"{best['RankICIR']:.2f}", "icon": "radar"},
    ])

    section_title(tr("多指标可视化", "Multi-Metric Comparison"), "RELATIVE PROFILE · ABSOLUTE RANKING")
    radar_column, ranking_column = st.columns([1.08, 1.0], gap="large")
    with radar_column:
        with st.container(border=True):
            _render_radar_chart(comparison)
            st.caption(tr("雷达图按同一批模型逐指标归一化到 0–100%，用于比较形状；准确数值以右侧排名和下方表格为准。",
                          "The radar normalizes each metric to 0–100% within this model set. Use the ranking and table for exact values."))
    with ranking_column:
        with st.container(border=True):
            _render_metric_ranking(comparison)

    with st.expander(tr("查看实验时间切分与报告文件", "View Time Splits and Report Files"), expanded=False):
        split = result.get("split") or {}
        split_columns = st.columns(3)
        for column, (name, label) in zip(
            split_columns,
            (("train", tr("训练集", "Train")), ("valid", tr("验证集", "Validation")),
             ("test", tr("测试集", "Test"))),
        ):
            part = split.get(name) or {}
            with column:
                st.markdown(f"**{label}**")
                st.caption(
                    f"{part.get('start', '—')} → {part.get('end', '—')}  ·  " +
                    tr(f"{part.get('n_dates', 0)} 个交易日",
                       f"{part.get('n_dates', 0)} trading days")
                )
        reports = result.get("reports") or {}
        if reports:
            st.caption(f"CSV：{reports.get('csv', '—')}")
            st.caption(f"JSON：{reports.get('json', '—')}")

    section_title(tr("完整指标", "Full Metrics"), "MODEL COMPARISON")
    percentage_columns = [
        "IC", "RankIC", tr("IC 正向比例", "IC Positive Ratio"),
        tr("RankIC 正向比例", "RankIC Positive Ratio"),
        "Precision@K", "NDCG@K", tr("Top-K 平均收益", "Top-K Mean Return"),
        tr("头尾收益差", "Top-Bottom Spread"),
    ]
    column_config = {
        column: st.column_config.NumberColumn(format="percent")
        for column in percentage_columns if column in comparison.columns
    }
    column_config.update({
        "ICIR": st.column_config.NumberColumn(format="%.3f"),
        "RankICIR": st.column_config.NumberColumn(format="%.3f"),
        tr("训练秒数", "Training Seconds"): st.column_config.NumberColumn(format="%.2f s"),
        tr("推理秒数", "Inference Seconds"): st.column_config.NumberColumn(format="%.3f s"),
    })
    st.dataframe(
        comparison,
        hide_index=True,
        width="stretch",
        column_config=column_config,
    )


def _render_stock_rankings(candidates: list[dict], status: dict) -> None:
    available = [item["name"] for item in candidates if item.get("available")]
    completed = (status.get("result") or {}).get("models_completed") or []
    ranked_models = [name for name in completed if name in available]
    options = ranked_models or available
    if not options:
        empty_state(tr("暂无可查询模型", "No models available"),
                    tr("请先完成至少一个模型的训练。", "Train at least one model first."),
                    icon="list-ordered")
        return

    control_1, control_2, control_3 = st.columns([1.1, 0.8, 1.0])
    model_name = control_1.selectbox(
        tr("模型", "Model"),
        options,
        format_func=_model_label,
        key="panel_rank_model",
    )
    top_k = control_2.selectbox(
        tr("显示数量", "Rows"),
        [10, 20, 30, 50],
        index=1,
        key="panel_rank_top_k",
    )
    balanced = control_3.toggle(
        tr("行业均衡选择", "Balanced Selection"),
        value=True,
        help=tr("按行业轮转选择；若行业缺失则按交易所。模型原始 rank 不会被修改。",
                "Rotate by industry, or exchange when industry is missing. Raw model ranks are unchanged."),
        key="panel_rank_balanced",
    )

    try:
        initial = get(
            "/models/compare/rankings",
            params={
                "model_name": model_name,
                "top_k": int(top_k),
                "balanced": str(bool(balanced)).lower(),
            },
        )
    except ApiError as exc:
        empty_state(
            tr(f"{_model_label(model_name)} 暂无排名",
               f"No ranking for {_model_label(model_name)}"),
            tr(f"请先在“实验配置”中训练该模型。{exc}",
               f"Train this model in Experiment Setup first. {exc}"),
            icon="database-zap",
        )
        return

    dates = list(reversed(initial.get("available_dates") or [initial.get("date")]))
    dates = [value for value in dates if value]
    selected_date = st.selectbox(
        tr("测试集日期", "Test Date"),
        dates,
        index=0,
        key=f"panel_rank_date_{model_name}",
        help=tr("这里只展示冻结测试集上的历史排名与事后真实收益，不是实时荐股。",
                "This view shows historical frozen-test rankings and realized returns, not live recommendations."),
    )
    payload = initial
    if selected_date != initial.get("date"):
        try:
            payload = get(
                "/models/compare/rankings",
                params={
                    "model_name": model_name,
                    "date": selected_date,
                    "top_k": int(top_k),
                    "balanced": str(bool(balanced)).lower(),
                },
            )
        except ApiError as exc:
            st.error(str(exc))
            return

    rows = pd.DataFrame(payload.get("rows") or [])
    if rows.empty:
        empty_state(tr("该日期没有排名", "No ranking for this date"),
                    tr("请选择其他测试日期。", "Select another test date."), icon="calendar-x")
        return

    method_labels = {
        "industry": tr("行业轮转", "Industry Rotation"),
        "exchange": tr("交易所轮转", "Exchange Rotation"),
        "risk_exchange": tr("交易所 × 波动分层", "Exchange × Volatility Tier"),
        "model_rank": tr("模型 Top-K", "Model Top-K"),
    }
    metric_grid([
        {
            "label": tr("当前模型", "Current Model"),
            "value": _model_label(model_name),
            "icon": "cpu",
        },
        {"label": tr("排名日期", "Ranking Date"), "value": payload.get("date", "—"), "icon": "calendar"},
        {
            "label": tr("选择方式", "Selection Method"),
            "value": method_labels.get(payload.get("selection_method"), tr("模型排名", "Model Ranking")),
            "icon": "shuffle",
            "tone": "bid" if balanced else "signal",
        },
        {
            "label": tr("覆盖分组", "Groups Covered"),
            "value": str(payload.get("group_count", 0)),
            "delta": tr(f"候选池 {payload.get('total_candidates', 0)} 只",
                         f"{payload.get('total_candidates', 0)} candidates"),
            "icon": "network",
        },
    ])

    chart_rows = rows.sort_values("balanced_pick_rank", ascending=False).copy()
    stock_col = tr("股票", "Stock")
    chart_rows[stock_col] = chart_rows.apply(
        lambda row: f"#{int(row['rank'])}  {row.get('name') or row['ts_code']}", axis=1
    )
    industries = chart_rows["balance_group"].fillna(tr("其他", "Other")).astype(str)
    industry_names = list(dict.fromkeys(industries.tolist()))
    palette = [
        PLOTLY_COLORS["primary"],
        PLOTLY_COLORS["bid"],
        "#8B5CF6",
        "#F59E0B",
        "#0891B2",
        "#DB2777",
        "#64748B",
    ]
    color_map = {
        industry: palette[index % len(palette)]
        for index, industry in enumerate(industry_names)
    }
    figure = go.Figure(go.Bar(
        x=chart_rows["raw_score"],
        y=chart_rows[stock_col],
        orientation="h",
        marker_color=[color_map[value] for value in industries],
        customdata=chart_rows[["ts_code", "balance_group", "rank_pct"]].to_numpy(),
        hovertemplate=(
            tr("股票 %{customdata[0]}<br>均衡分组 %{customdata[1]}<br>"
               "模型分数 %{x:.5f}<br>排名百分位 %{customdata[2]:.1%}<extra></extra>",
               "Stock %{customdata[0]}<br>Balance group %{customdata[1]}<br>"
               "Model score %{x:.5f}<br>Rank percentile %{customdata[2]:.1%}<extra></extra>")
        ),
    ))
    figure.update_layout(**plotly_layout(
        height=max(420, 25 * len(chart_rows) + 110),
        title=tr("独立模型分数与原始名次", "Independent Model Scores and Raw Ranks"),
        margin=dict(t=62, b=38, l=150, r=36),
        showlegend=False,
    ))
    figure.update_xaxes(title=tr("raw_score（仅在当前模型内部比较）",
                                 "raw_score (comparable only within this model)"))
    show_plotly(figure)

    table = rows.rename(columns={
        "balanced_pick_rank": tr("均衡序号", "Balanced Order"),
        "rank": tr("模型原始名次", "Raw Model Rank"),
        "ts_code": tr("股票代码", "Ticker"),
        "name": tr("股票名称", "Stock Name"),
        "industry": tr("行业", "Industry"),
        "balance_group": tr("均衡分组", "Balance Group"),
        "raw_score": tr("模型分数", "Model Score"),
        "rank_pct": tr("排名百分位", "Rank Percentile"),
        "future_excess_return": tr("未来5日真实超额收益", "Realized 5D Excess Return"),
    })
    visible = [column for column in (
        tr("均衡序号", "Balanced Order"),
        tr("模型原始名次", "Raw Model Rank"),
        tr("股票代码", "Ticker"),
        tr("股票名称", "Stock Name"),
        tr("行业", "Industry"),
        tr("均衡分组", "Balance Group"),
        tr("模型分数", "Model Score"),
        tr("排名百分位", "Rank Percentile"),
        tr("未来5日真实超额收益", "Realized 5D Excess Return"),
    ) if column in table.columns]
    st.dataframe(
        table[visible],
        hide_index=True,
        width="stretch",
        column_config={
            tr("模型分数", "Model Score"): st.column_config.NumberColumn(format="%.5f"),
            tr("排名百分位", "Rank Percentile"): st.column_config.NumberColumn(format="percent"),
            tr("未来5日真实超额收益", "Realized 5D Excess Return"): st.column_config.NumberColumn(format="percent"),
        },
    )
    st.caption(tr(
        "模型原始名次来自该模型当日 raw_score；均衡序号只决定展示/候选顺序。"
        "未来收益字段仅用于历史评价，不参与当日预测。",
        "Raw rank comes from that model's daily raw_score; balanced order affects display only. "
        "Future return is used for historical evaluation and is not an input to the prediction.",
    ))


def _render_live_prediction(candidates: list[dict], live_status: dict) -> None:
    saved = live_status.get("saved_models") or []
    trained = [item["name"] for item in saved if item.get("trained")]
    available = {
        item["name"] for item in candidates if item.get("available")
    }
    trained = [name for name in trained if name in available]

    with st.container(border=True):
        section_title(tr("最新行情推理", "Latest Market Inference"),
                      "FETCH → FEATURES → SAVED MODELS → RANKS")
        st.caption(
            tr("只增量更新日频 OHLCV 并加载已有模型权重，不执行 fit，也不会改变已训练模型。",
               "Only daily OHLCV is updated incrementally. Saved weights are loaded without calling fit or changing trained models.")
        )
        control_a, control_b, control_c = st.columns([1.45, 0.7, 0.9])
        selected = control_a.multiselect(
            tr("参与预测的已训练模型", "Trained Models for Prediction"),
            options=trained,
            default=trained,
            format_func=_model_label,
            key="panel_live_models",
        )
        top_k = control_b.number_input(
            "Top-K",
            min_value=1,
            max_value=50,
            value=10,
            step=1,
            key="panel_live_top_k",
        )
        refresh_data = control_c.toggle(
            tr("更新最新日线", "Refresh Latest Daily Data"),
            value=True,
            help=tr("通过 AkShare 增量更新最近 120 天；网络失败时保留原缓存。",
                    "Incrementally refresh the latest 120 days via AkShare; keep cached data if the network fails."),
            key="panel_live_refresh",
        )
        running = live_status.get("status") == "running"
        label = (
            tr("更新行情并运行预测", "Refresh Data and Predict")
            if refresh_data else tr("使用缓存运行预测", "Predict from Cache")
        )
        if st.button(
            label,
            type="primary",
            disabled=not selected or running,
            width="stretch",
            icon=":material/play_arrow:",
        ):
            try:
                with st.spinner(tr("正在更新行情并加载已训练模型……",
                                   "Refreshing market data and loading trained models…")):
                    result = post("/models/live-predict", json={
                        "models": selected,
                        "top_k": int(top_k),
                        "refresh_data": bool(refresh_data),
                    })
                st.session_state["panel_live_result"] = result
                st.success(tr("最新行情预测完成，全程未重新训练模型。",
                              "Latest-market prediction completed without retraining."))
                st.rerun()
            except ApiError as exc:
                st.error(str(exc))

    result = (
        st.session_state.get("panel_live_result")
        or live_status.get("result")
        or {}
    )
    if not result:
        empty_state(
            tr("尚无最新行情预测", "No Latest-Market Prediction Yet"),
            tr("点击上方按钮后，系统会更新日线并加载已有权重，对同一股票横截面进行预测。",
               "Use the button above to refresh daily data, load saved weights, and predict the same stock cross-section."),
            icon="scan-line",
        )
        return

    refresh = result.get("refresh") or {}
    coverage = result.get("coverage") or {}
    metric_grid([
        {
            "label": tr("预测日期", "Prediction Date"),
            "value": result.get("as_of", "—"),
            "delta": tr(f"生成于 {result.get('generated_at', '—')}",
                         f"Generated {result.get('generated_at', '—')}"),
            "icon": "calendar-check",
            "tone": "signal",
        },
        {
            "label": tr("完成模型", "Completed Models"),
            "value": str(len(result.get("models_completed") or [])),
            "delta": tr("全部加载已有权重", "All loaded from saved weights"),
            "icon": "boxes",
            "tone": "bid",
        },
        {
            "label": tr("股票覆盖", "Stock Coverage"),
            "value": f"{coverage.get('stocks_on_date', 0)} / {coverage.get('total_stocks', 0)}",
            "delta": tr(f"覆盖率 {coverage.get('coverage_ratio', 0):.0%}",
                         f"Coverage {coverage.get('coverage_ratio', 0):.0%}"),
            "icon": "scan-search",
        },
        {
            "label": tr("流程模式", "Workflow Mode"),
            "value": "PREDICT ONLY",
            "delta": tr(f"总耗时 {result.get('duration_seconds', 0):.1f}s · NO FIT",
                         f"Total {result.get('duration_seconds', 0):.1f}s · NO FIT"),
            "icon": "zap",
        },
    ])

    if refresh.get("fallback_to_cache"):
        failed = int(refresh.get("failed") or 0)
        level = "warn" if failed else "info"
        message = (
            tr(f"最新行情更新有 {failed} 只股票失败，失败股票继续使用本地缓存。",
               f"Latest-data refresh failed for {failed} stocks; cached data was retained for them.")
            if failed
            else tr("本次使用本地行情缓存运行预测。", "Prediction used the local market-data cache.")
        )
        alert_row(message, level=level, icon="database")
    else:
        alert_row(
            tr(f"已更新 {refresh.get('updated', 0)} 只股票，最新市场日期 {refresh.get('latest_market_date', '—')}。",
               f"Updated {refresh.get('updated', 0)} stocks; latest market date: {refresh.get('latest_market_date', '—')}."),
            level="ok",
            icon="database",
        )
    if result.get("errors"):
        for model_name, message in result["errors"].items():
            st.warning(f"{_model_label(model_name)}: {message}")

    summaries = pd.DataFrame(result.get("model_summaries") or [])
    if not summaries.empty:
        summaries["model_name"] = summaries["model_name"].map(_model_label)
        summary_table = summaries.rename(columns={
            "model_name": tr("模型", "Model"),
            "top_stock": tr("第一名代码", "Top Ticker"),
            "top_stock_name": tr("第一名股票", "Top Stock"),
            "top_score": tr("原始分数", "Raw Score"),
            "inference_seconds": tr("模型推理秒数", "Inference Seconds"),
            "trained_at": tr("模型训练时间", "Trained At"),
        })
        section_title(tr("模型运行摘要", "Model Run Summary"), "SAVED ARTIFACTS · NO RETRAIN")
        st.dataframe(
            summary_table[[
                tr("模型", "Model"), tr("第一名代码", "Top Ticker"),
                tr("第一名股票", "Top Stock"), tr("原始分数", "Raw Score"),
                tr("模型推理秒数", "Inference Seconds"), tr("模型训练时间", "Trained At"),
            ]],
            hide_index=True,
            width="stretch",
            column_config={
                tr("原始分数", "Raw Score"): st.column_config.NumberColumn(format="%.5f"),
                tr("模型推理秒数", "Inference Seconds"): st.column_config.NumberColumn(format="%.4f s"),
            },
        )

    correlation_rows = pd.DataFrame(result.get("rank_correlation") or [])
    overlap_rows = pd.DataFrame(result.get("top_k_overlap") or [])
    section_title(tr("模型排序比较", "Model Ranking Comparison"),
                  "RANK CORRELATION · TOP-K OVERLAP")
    correlation_column, overlap_column = st.columns([1.08, 1.0], gap="large")
    with correlation_column:
        with st.container(border=True):
            if not correlation_rows.empty:
                correlation = correlation_rows.pivot(
                    index="model_a", columns="model_b", values="correlation"
                )
                labels = [_model_label(name) for name in correlation.columns]
                figure = go.Figure(go.Heatmap(
                    z=correlation.to_numpy(dtype=float),
                    x=labels,
                    y=[_model_label(name) for name in correlation.index],
                    zmin=-1,
                    zmax=1,
                    colorscale=[
                        [0.0, "#DC2626"],
                        [0.5, "#F8FAFC"],
                        [1.0, PLOTLY_COLORS["primary"]],
                    ],
                    text=correlation.to_numpy(dtype=float),
                    texttemplate="%{text:.2f}",
                    hovertemplate="%{y} × %{x}<br>Spearman %{z:.3f}<extra></extra>",
                ))
                figure.update_layout(**plotly_layout(
                    height=420,
                    title=tr("全股票排名相关性", "All-Stock Rank Correlation"),
                    margin=dict(t=62, b=76, l=100, r=28),
                ))
                show_plotly(figure)
    with overlap_column:
        with st.container(border=True):
            if not overlap_rows.empty:
                pair_col = tr("模型组合", "Model Pair")
                overlap_rows[pair_col] = overlap_rows.apply(
                    lambda row: (
                        f"{_model_label(row['model_a'])} × "
                        f"{_model_label(row['model_b'])}"
                    ),
                    axis=1,
                )
                ordered = overlap_rows.sort_values("jaccard")
                figure = go.Figure(go.Bar(
                    x=ordered["jaccard"],
                    y=ordered[pair_col],
                    orientation="h",
                    marker_color=PLOTLY_COLORS["primary"],
                    text=ordered["intersection"],
                    texttemplate=tr("共同 %{text} 只", "%{text} shared"),
                    textposition="outside",
                    hovertemplate="%{y}<br>Jaccard %{x:.1%}<extra></extra>",
                ))
                figure.update_layout(**plotly_layout(
                    height=420,
                    title=tr(f"Top-{result.get('top_k', 10)} 交集",
                             f"Top-{result.get('top_k', 10)} Overlap"),
                    margin=dict(t=62, b=42, l=154, r=48),
                    showlegend=False,
                ))
                figure.update_xaxes(range=[0, 1], tickformat=".0%")
                show_plotly(figure)

    matrix = pd.DataFrame(result.get("rank_matrix") or [])
    if not matrix.empty:
        model_names = result.get("models_completed") or []
        sort_model = st.selectbox(
            tr("排名矩阵排序基准", "Sort Ranking Matrix By"),
            model_names,
            format_func=_model_label,
            key="panel_live_matrix_sort",
        )
        rank_columns = [f"rank_{name}" for name in model_names if f"rank_{name}" in matrix]
        matrix = matrix.sort_values(f"rank_{sort_model}")
        display = matrix[[
            column for column in ("ts_code", "name", "industry", *rank_columns)
            if column in matrix.columns
        ]].rename(columns={
            "ts_code": tr("股票代码", "Ticker"),
            "name": tr("股票名称", "Stock Name"),
            "industry": tr("行业", "Industry"),
            **{
                f"rank_{name}": _model_label(name)
                for name in model_names
            },
        })
        section_title(tr("逐股票排名矩阵", "Per-Stock Ranking Matrix"),
                      "ONE STOCK · FIVE INDEPENDENT RANKS")
        st.dataframe(display, hide_index=True, width="stretch", height=560)

    ranking_source = result.get("balanced_rankings") or {}
    if ranking_source:
        section_title(tr("单模型最新候选", "Latest Candidates by Model"), "MODEL-SPECIFIC TOP-K")
        selected_model = st.selectbox(
            tr("查看模型候选", "View Model Candidates"),
            list(ranking_source),
            format_func=_model_label,
            key="panel_live_ranking_model",
        )
        rows = pd.DataFrame(ranking_source.get(selected_model) or [])
        if not rows.empty:
            rows = rows.rename(columns={
                "balanced_pick_rank": tr("候选序号", "Candidate Order"),
                "rank": tr("模型原始名次", "Raw Model Rank"),
                "ts_code": tr("股票代码", "Ticker"),
                "name": tr("股票名称", "Stock Name"),
                "industry": tr("行业", "Industry"),
                "balance_group": tr("均衡分组", "Balance Group"),
                "raw_score": tr("模型分数", "Model Score"),
                "rank_pct": tr("排名百分位", "Rank Percentile"),
            })
            visible = [column for column in (
                tr("候选序号", "Candidate Order"), tr("模型原始名次", "Raw Model Rank"),
                tr("股票代码", "Ticker"), tr("股票名称", "Stock Name"),
                tr("行业", "Industry"), tr("均衡分组", "Balance Group"),
                tr("模型分数", "Model Score"), tr("排名百分位", "Rank Percentile"),
            ) if column in rows.columns]
            st.dataframe(
                rows[visible],
                hide_index=True,
                width="stretch",
                column_config={
                    tr("模型分数", "Model Score"): st.column_config.NumberColumn(format="%.5f"),
                    tr("排名百分位", "Rank Percentile"): st.column_config.NumberColumn(format="percent"),
                },
            )
    st.caption(tr(
        "最新日期尚无未来 5 日真实收益，因此这里比较的是模型输出与排名一致性。"
        "需要等待标签成熟后，才能计算本次预测的 IC、RankIC 和收益指标。",
        "Realized five-day returns are not available for the latest date, so this view compares model outputs and ranking agreement. "
        "IC, RankIC, and return metrics can be computed after the labels mature.",
    ))


def _render_guide() -> None:
    metric_grid([
        {"label": tr("股票特征", "Stock Features"), "value": "18", "delta": tr("量价与波动", "Price, volume & volatility"), "icon": "candlestick-chart"},
        {"label": tr("市场特征", "Market Features"), "value": "8", "delta": tr("市场状态", "Market state"), "icon": "line-chart"},
        {"label": tr("统一窗口", "Unified Window"), "value": "8D", "delta": tr("默认历史长度", "Default lookback"), "icon": "calendar-range"},
        {"label": tr("预测目标", "Prediction Target"), "value": "5D", "delta": tr("未来超额收益排名", "Future excess-return rank"), "icon": "target"},
    ])
    section_title(tr("运行流程", "Workflow"), "TRAIN ONCE · PREDICT REPEATEDLY")
    c1, c2 = st.columns(2, gap="large")
    with c1:
        alert_row(tr("1 · 离线训练模型，并保存权重与各自 Adapter。",
                     "1 · Train models offline and save weights and adapters."), level="ok", icon="archive")
        alert_row(tr("2 · 点击按钮时只增量更新最新日线。",
                     "2 · Incrementally refresh only the latest daily data."), level="ok", icon="database")
    with c2:
        alert_row(tr("3 · 加载已有权重，对同一最新横截面执行 predict。",
                     "3 · Load saved weights and predict the same latest cross-section."), level="ok", icon="cpu")
        alert_row(tr("4 · 并排展示五个模型的排名和 Top-K 重合度。",
                     "4 · Compare five independent rankings and Top-K overlap."), level="ok", icon="bar-chart-3")

    with st.expander(tr("模型需要更新时的离线训练命令",
                        "Offline Training Commands for Model Updates"), expanded=False):
        st.code(
            "python scripts/panel/fetch_universe.py --max 50\n"
            "python scripts/panel/build_dataset.py --max-stocks 50\n"
            "python scripts/panel/train_models.py "
            "--models ridge random_forest lightgbm lite_rank master_lite --max-stocks 50",
            language="text",
        )


def render() -> None:
    page_header(
        tr("模型实验室", "Model Lab"),
        tr("更新最新日线，加载五个已训练模型，实时生成并比较各自股票排名。",
           "Refresh the latest daily data, load five trained models, and compare their stock rankings."),
        eyebrow="Panel · Saved Model Inference",
        icon="flask-conical",
        status="GPU READY",
    )

    try:
        candidate_data = get("/models/candidates")
        candidates = candidate_data.get("models") or []
        status = get("/models/compare/status")
        live_status = get("/models/live-predict/status")
    except Exception as exc:
        empty_state(tr("模型服务暂不可用", "Model service unavailable"), str(exc), icon="circle-alert")
        return

    available_count = sum(bool(item.get("available")) for item in candidates)
    total_count = len(candidates)
    saved_models = live_status.get("saved_models") or []
    trained_count = sum(bool(item.get("trained")) for item in saved_models)
    live_result = live_status.get("result") or {}
    metric_grid([
        {
            "label": tr("已训练模型", "Trained Models"),
            "value": f"{trained_count} / {available_count}",
            "delta": tr("权重可直接加载", "Weights ready to load"),
            "icon": "boxes",
            "tone": "bid",
        },
        {
            "label": tr("最近预测日", "Latest Prediction Date"),
            "value": live_result.get("as_of", "—"),
            "delta": tr("统一股票横截面", "Unified stock cross-section"),
            "icon": "calendar-check",
            "tone": "signal",
        },
        {
            "label": tr("默认操作", "Default Action"),
            "value": "PREDICT",
            "delta": tr("更新行情 · 不训练", "Refresh data · No training"),
            "icon": "play",
        },
        {
            "label": tr("比较输出", "Comparison Output"),
            "value": "5 RANKS",
            "delta": tr("相关性 · Top-K 交集", "Correlation · Top-K overlap"),
            "icon": "list-ordered",
        },
    ])
    ticker_bar([
        ("TRAIN MODE", "OFF"),
        ("LOOKBACK", "8D"),
        ("HORIZON", "5D"),
        ("ACTION", "FETCH + PREDICT"),
    ])

    live_tab, result_tab, ranking_tab, setup_tab, guide_tab = st.tabs([
        tr("最新行情预测", "Latest Prediction"),
        tr("历史测试结果", "Historical Test Results"),
        tr("历史测试排名", "Historical Rankings"),
        tr("离线训练维护", "Offline Training"),
        tr("数据与流程", "Data & Workflow"),
    ])
    with live_tab:
        _render_live_prediction(candidates, live_status)
    with result_tab:
        _render_results(status)
    with ranking_tab:
        _render_stock_rankings(candidates, status)
    with setup_tab:
        _render_setup(candidates, status)
    with guide_tab:
        _render_guide()
