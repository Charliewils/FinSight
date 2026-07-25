"""模型对比：同一切分下对照 LightGBM / XGBoost / LSTM / StockMixer。"""
from __future__ import annotations

import math
from typing import Any, Optional

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from frontend.api_client import ApiError, get
from frontend.i18n import tr
from frontend.ui import (
    alert_row,
    empty_state,
    page_header,
    plotly_layout,
    section_title,
    show_plotly,
    ticker_bar,
)
from frontend.ui.agent_context import set_agent_context
MODEL_COLORS = {
    "lgbm": "#0F766E",
    "xgboost": "#B45309",
    "lstm": "#475569",
    "stockmixer": "#2563EB",
}

MODEL_ORDER = ("lgbm", "xgboost", "lstm", "stockmixer")

def _primary_metrics() -> tuple[tuple[str, str], ...]:
    return (
        ("rank_icir", "RankICIR"),
        ("icir", "ICIR"),
        ("rank_ic", "RankIC"),
        ("precision_at_k", "Precision@K"),
        ("sharpe", "Sharpe"),
        ("annual_return", tr("年化收益", "Annual Return")),
    )

_REGISTRY_LABELS = {
    "deployed": ("已部署", "Deployed"),
    "registered": ("已注册", "Registered"),
    "contrast": ("仅对照", "Contrast only"),
    "unregistered": ("未注册", "Unregistered"),
}


def _fmt(value: Any, *, pct: bool = False, digits: int = 4) -> str:
    if value is None or (isinstance(value, float) and (math.isnan(value) or math.isinf(value))):
        return "—"
    if pct:
        return f"{float(value):.1%}"
    if isinstance(value, (int,)) and not isinstance(value, bool):
        return f"{value:,}"
    return f"{float(value):.{digits}f}"


def _registry_label(status: str) -> str:
    zh, en = _REGISTRY_LABELS.get(status, (status, status))
    return tr(zh, en)


def _metric_value(model: dict, key: str) -> Optional[float]:
    metrics = model.get("metrics") or {}
    value = metrics.get(key)
    if value is None:
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if math.isnan(number) or math.isinf(number):
        return None
    return number


def _rank_models(models: list[dict], metric_key: str) -> dict[str, int]:
    scored = []
    for model in models:
        value = _metric_value(model, metric_key)
        if value is None:
            continue
        scored.append((model["key"], value))
    scored.sort(key=lambda item: item[1], reverse=True)
    return {key: index + 1 for index, (key, _) in enumerate(scored)}


def _radar_scores(frame: pd.DataFrame, metrics: list[str]) -> pd.DataFrame:
    """逐列 min-max 归一化到 [0, 1]，供雷达图使用。"""
    scores = frame[metrics].astype(float).copy()
    for column in metrics:
        series = scores[column]
        lo, hi = float(series.min()), float(series.max())
        if math.isclose(lo, hi):
            scores[column] = 0.5
        else:
            scores[column] = (series - lo) / (hi - lo)
    return scores


def _models_frame(models: list[dict]) -> pd.DataFrame:
    rows = []
    for model in models:
        row = {"key": model["key"], "model": model["label"]}
        row.update(model.get("metrics") or {})
        rows.append(row)
    return pd.DataFrame(rows)


def _fairness_strip(fairness: dict, saved_at: str | None) -> None:
    items = [
        ("TRAIN", f"{fairness.get('train_start') or '—'} → {fairness.get('train_end') or '—'}"),
        ("VAL", f"{fairness.get('val_start') or '—'} → {fairness.get('val_end') or '—'}"),
        ("TEST", f"{fairness.get('test_start') or '—'} → {fairness.get('test_end') or '—'}"),
        ("UNIVERSE", str(fairness.get("n_codes_common") or fairness.get("n_codes") or "—")),
        ("HORIZON", str(fairness.get("horizon") or "—")),
        ("TOP-K", str(fairness.get("top_k") or "—")),
    ]
    if saved_at:
        items.append(("RUN", saved_at))
    parts = []
    for index, (key, value) in enumerate(items):
        if index:
            parts.append('<span class="fs-fairness__sep"></span>')
        parts.append(
            f'<span class="fs-fairness__item">'
            f'<span class="fs-fairness__key">{key}</span>'
            f'<span class="fs-fairness__val">{value}</span></span>'
        )
    st.markdown(
        f'<div class="fs-fairness">'
        f'<div class="fs-fairness__eyebrow">SAME SPLIT · SAME UNIVERSE · SAME LABEL</div>'
        f'<div class="fs-fairness__row">{"".join(parts)}</div>'
        f"</div>",
        unsafe_allow_html=True,
    )


def _scoreboard(models: list[dict], metric_key: str, metric_label: str) -> None:
    ranks = _rank_models(models, metric_key)
    cards = []
    for model in models:
        key = model["key"]
        color = MODEL_COLORS.get(key, "#2563EB")
        value = _metric_value(model, metric_key)
        rank = ranks.get(key)
        winner = " fs-lane--winner" if rank == 1 else ""
        registry = model.get("registry") or {}
        status = _registry_label(str(registry.get("status") or "unregistered"))
        rank_html = (
            f'<span class="fs-lane__rank">#{rank}</span>' if rank else '<span class="fs-lane__rank">—</span>'
        )
        pct = metric_key == "annual_return"
        cards.append(
            f'<div class="fs-lane{winner}" style="--lane-color:{color}">'
            f'<div class="fs-lane__top">'
            f'<span class="fs-lane__name">{model["label"]}</span>'
            f"{rank_html}"
            f"</div>"
            f'<div class="fs-lane__metric">{metric_label}</div>'
            f'<div class="fs-lane__value">{_fmt(value, pct=pct, digits=4 if not pct else 1)}</div>'
            f'<div class="fs-lane__meta">'
            f'<span>IC {_fmt(_metric_value(model, "ic"))}</span>'
            f'<span>P@K {_fmt(_metric_value(model, "precision_at_k"))}</span>'
            f'<span>{status}</span>'
            f"</div>"
            f"</div>"
        )
    st.markdown(f'<div class="fs-scoreboard">{"".join(cards)}</div>', unsafe_allow_html=True)


def _detail_table(models: list[dict]) -> pd.DataFrame:
    frame = _models_frame(models)
    if frame.empty:
        return frame
    top_k_label = "Precision@K"
    columns = [
        ("model", tr("模型", "Model")),
        ("rank_icir", "RankICIR"),
        ("rank_ic", "RankIC"),
        ("icir", "ICIR"),
        ("ic", "IC"),
        ("precision_at_k", top_k_label),
        ("sharpe", "Sharpe"),
        ("annual_return", tr("年化收益", "Annual Return")),
        ("max_drawdown", tr("最大回撤", "Max Drawdown")),
        ("n_days", tr("交易日", "Days")),
        ("n_pairs", tr("样本数", "Pairs")),
    ]
    keep = [src for src, _ in columns if src in frame.columns]
    view = frame[keep].rename(columns={src: dst for src, dst in columns if src in keep})
    return view


def _highlight_best(frame: pd.DataFrame) -> Any:
    higher_better = {
        "RankICIR", "RankIC", "ICIR", "IC", "Precision@K", "Sharpe",
        tr("年化收益", "Annual Return"),
    }
    lower_better = {tr("最大回撤", "Max Drawdown")}

    def _style(col: pd.Series):
        name = col.name
        styles = [""] * len(col)
        if name not in higher_better and name not in lower_better:
            return styles
        numeric = pd.to_numeric(col, errors="coerce")
        if numeric.isna().all():
            return styles
        best = numeric.min() if name in lower_better else numeric.max()
        for index, value in enumerate(numeric):
            if pd.isna(value) or value != best:
                continue
            styles[index] = "background-color: rgba(37, 99, 235, 0.10); font-weight: 600;"
        return styles

    return frame.style.apply(_style)


def _chart_radar(models: list[dict]) -> go.Figure:
    metrics = ["rank_icir", "icir", "rank_ic", "precision_at_k", "sharpe"]
    labels = ["RankICIR", "ICIR", "RankIC", "Precision@K", "Sharpe"]
    frame = _models_frame(models)
    scores = _radar_scores(frame, metrics)
    fig = go.Figure()
    for index, model in enumerate(models):
        values = [float(scores.loc[index, metric]) for metric in metrics]
        values.append(values[0])
        fig.add_trace(go.Scatterpolar(
            r=values,
            theta=labels + [labels[0]],
            name=model["label"],
            line=dict(color=MODEL_COLORS.get(model["key"], "#2563EB"), width=2),
            fill="toself",
            fillcolor=MODEL_COLORS.get(model["key"], "#2563EB"),
            opacity=0.18,
        ))
    fig.update_layout(**plotly_layout(
        title=tr("归一化能力雷达", "Normalized capability radar"),
        polar=dict(
            bgcolor="#FFFFFF",
            radialaxis=dict(visible=True, range=[0, 1], gridcolor="#E5E7EB"),
            angularaxis=dict(gridcolor="#E5E7EB"),
        ),
        showlegend=True,
        height=420,
        margin=dict(t=56, b=32, l=48, r=48),
    ))
    return fig


def _chart_ranking_bars(models: list[dict], metric_key: str, metric_label: str) -> go.Figure:
    ordered = sorted(
        models,
        key=lambda model: _metric_value(model, metric_key) if _metric_value(model, metric_key) is not None else -1e9,
        reverse=True,
    )
    labels = [model["label"] for model in ordered]
    values = [_metric_value(model, metric_key) for model in ordered]
    colors = [MODEL_COLORS.get(model["key"], "#2563EB") for model in ordered]
    is_pct = metric_key == "annual_return"
    texts = [_fmt(value, pct=is_pct) for value in values]

    numeric = [v for v in values if v is not None]
    lo = min(numeric + [0.0]) if numeric else 0.0
    hi = max(numeric + [0.0]) if numeric else 1.0
    pad = max(abs(hi - lo) * 0.22, abs(hi) * 0.18, abs(lo) * 0.18, 0.05)
    x_min = lo - pad if lo < 0 else min(0.0, lo)
    x_max = hi + pad

    fig = go.Figure(go.Bar(
        y=labels,
        x=values,
        orientation="h",
        marker_color=colors,
        text=texts,
        textposition="outside",
        textfont=dict(size=13, color="#0F172A"),
        cliponaxis=False,
        showlegend=False,
        hovertemplate="%{y}: %{x}<extra></extra>",
    ))
    fig.update_layout(**plotly_layout(
        title=tr(f"{metric_label} 排名", f"{metric_label} ranking"),
        height=380,
        bargap=0.28,
        xaxis=dict(
            title=metric_label,
            range=[x_min, x_max],
            automargin=True,
        ),
        yaxis=dict(autorange="reversed", automargin=True),
        margin=dict(t=52, b=40, l=110, r=96),
    ))
    return fig


def _chart_grouped(models: list[dict], keys: list[str], labels: list[str], title: str) -> go.Figure:
    fig = go.Figure()
    for model in models:
        fig.add_trace(go.Bar(
            name=model["label"],
            x=labels,
            y=[_metric_value(model, key) for key in keys],
            marker_color=MODEL_COLORS.get(model["key"], "#2563EB"),
        ))
    fig.update_layout(**plotly_layout(
        title=title,
        barmode="group",
        height=420,
        margin=dict(t=56, b=40, l=48, r=24),
    ))
    return fig


def _chart_ic_series(ic_series: dict[str, list[dict]], models: list[dict]) -> Optional[go.Figure]:
    if not ic_series:
        return None
    fig = go.Figure()
    for model in models:
        rows = ic_series.get(model["key"]) or []
        if not rows:
            continue
        frame = pd.DataFrame(rows)
        frame["date"] = pd.to_datetime(frame["date"])
        frame = frame.sort_values("date")
        # 7 日滚动均值，降低噪声便于读趋势
        smooth = frame["rank_ic"].rolling(7, min_periods=1).mean()
        fig.add_trace(go.Scatter(
            x=frame["date"],
            y=smooth,
            mode="lines",
            name=model["label"],
            line=dict(color=MODEL_COLORS.get(model["key"], "#2563EB"), width=2),
        ))
    if not fig.data:
        return None
    fig.update_layout(**plotly_layout(
        title=tr("测试期滚动 RankIC（7 日均值）", "Rolling RankIC in test window (7-day mean)"),
        height=420,
        yaxis_title="RankIC",
        hovermode="x unified",
    ))
    return fig


def _chart_seed_stability(seed_rows: list[dict]) -> Optional[go.Figure]:
    if not seed_rows:
        return None
    frame = pd.DataFrame(seed_rows)
    fig = go.Figure(go.Bar(
        x=[f"seed {int(s)}" for s in frame["seed"]],
        y=frame["rank_ic"],
        marker_color=MODEL_COLORS["stockmixer"],
        text=[_fmt(v) for v in frame["rank_ic"]],
        textposition="outside",
    ))
    fig.update_layout(**plotly_layout(
        title=tr("StockMixer 多种子 RankIC", "StockMixer per-seed RankIC"),
        height=360,
        yaxis_title="RankIC",
        showlegend=False,
    ))
    return fig


def _meta_expander(data: dict, models: list[dict]) -> None:
    fairness = data.get("fairness") or {}
    with st.expander(tr("运行与元数据", "Run & metadata"), expanded=False):
        ticker_bar([
            ("REPORT", str(data.get("report_path") or "—")),
            ("COMMIT", str(data.get("git_commit") or "—")),
            ("COST", f"{fairness.get('cost_bps', '—')} bps"),
            ("SCOPE", "common_universe"),
        ])
        rows = []
        for model in models:
            registry = model.get("registry") or {}
            rows.append({
                tr("模型", "Model"): model["label"],
                tr("注册状态", "Registry"): _registry_label(str(registry.get("status") or "unregistered")),
                tr("模型 ID", "Model ID"): registry.get("model_id") or "—",
                tr("训练时间", "Trained At"): registry.get("trained_at") or "—",
                "Seeds": (
                    ", ".join(str(s) for s in (fairness.get("seeds") or []))
                    if model["key"] == "stockmixer" and fairness.get("seeds")
                    else "—"
                ),
            })
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
        st.caption(tr(
            "排名口径固定为 common_universe（全部模型样本交集）。重跑请使用 scripts/panel/run_benchmark.py。",
            "Ranking uses common_universe only. Re-run via scripts/panel/run_benchmark.py.",
        ))


def render() -> None:
    page_header(
        tr("模型对比", "Model Arena"),
        tr("同一股票池、同一时间切分下的四模型基准结果。",
           "Four-model benchmark under the same universe and date split."),
        eyebrow="Panel · Benchmark",
        icon="bar-chart-2",
        status="Compare Models",
    )

    try:
        data = get("/models/benchmark/latest")
    except ApiError as exc:
        empty_state(
            tr("无法加载对照结果", "Unable to load benchmark"),
            str(exc),
            icon="circle-alert",
        )
        return
    except Exception as exc:
        empty_state(
            tr("后端未启动或接口异常", "Backend unavailable"),
            str(exc),
            icon="circle-alert",
        )
        return

    if not data.get("available"):
        empty_state(
            tr("还没有对照结果", "No benchmark yet"),
            data.get("message") or tr(
                "先跑一轮公平基准，再看四模型差距。",
                "Run a fair benchmark first, then compare the four models.",
            ),
            icon="bar-chart-2",
        )
        st.caption("`scripts/panel/run_benchmark.py`")
        return

    models = data.get("models") or []
    if not models:
        empty_state(
            tr("报告为空", "Empty report"),
            tr("Benchmark 报告中没有模型指标。", "No model metrics in the benchmark report."),
            icon="circle-alert",
        )
        return

    # 保持固定展示顺序
    order = {key: index for index, key in enumerate(MODEL_ORDER)}
    models = sorted(models, key=lambda item: order.get(item.get("key"), 99))

    fairness = data.get("fairness") or {}
    _fairness_strip(fairness, data.get("saved_at"))

    primary_metrics = _primary_metrics()
    metric_options = [key for key, _ in primary_metrics]
    metric_labels = {key: label for key, label in primary_metrics}
    metric_key = st.segmented_control(
        tr("记分板主指标", "Scoreboard metric"),
        options=metric_options,
        default="rank_icir",
        key="fs_benchmark_primary_metric",
        format_func=lambda value: metric_labels.get(value, value),
        label_visibility="collapsed",
        width="content",
    ) or "rank_icir"

    ranked = sorted(
        models,
        key=lambda m: (_metric_value(m, metric_key) is not None, _metric_value(m, metric_key) or float("-inf")),
        reverse=True,
    )
    leader = ranked[0] if ranked else {}
    set_agent_context({
        "page": "model_compare",
        "as_of": data.get("saved_at") or fairness.get("test_end"),
        "primary_metric": metric_key,
        "leader_key": leader.get("key"),
        "leader_label": leader.get("label") or leader.get("key"),
        "models": [
            {
                "key": m.get("key"),
                "label": m.get("label"),
                "rank_icir": _metric_value(m, "rank_icir"),
                "icir": _metric_value(m, "icir"),
                "rank_ic": _metric_value(m, "rank_ic"),
            }
            for m in models
        ],
    })

    st.caption(tr(
        "默认 RankICIR：排序相关 × 时间稳定性。可切换查看其他头条指标。",
        "Default RankICIR: ranking skill × temporal stability.",
    ))

    section_title(tr("四模型记分板", "Four-model scoreboard"), "SCOREBOARD")
    _scoreboard(models, metric_key, metric_labels[metric_key])

    tabs = st.segmented_control(
        tr("视图", "View"),
        options=["overview", "rank", "return", "stability", "table"],
        default="overview",
        key="fs_benchmark_view",
        format_func=lambda value: {
            "overview": tr("总览", "Overview"),
            "rank": tr("排序质量", "Rank quality"),
            "return": tr("收益与风险", "Return & risk"),
            "stability": tr("稳定性", "Stability"),
            "table": tr("明细表", "Table"),
        }.get(value, value),
        label_visibility="collapsed",
        width="content",
    ) or "overview"

    if tabs == "overview":
        # 排名图跟上方主指标 pills 同宽左对齐；雷达在下，避免右栏被挤扁、数字被裁切
        show_plotly(_chart_ranking_bars(models, metric_key, metric_labels[metric_key]))
        show_plotly(_chart_radar(models))
        alert_row(
            tr(
                "上方排名跟随记分板主指标；雷达为同指标内归一化，只表达相对形状。",
                "The ranking above follows the scoreboard metric; the radar is min-max normalized per axis.",
            ),
            level="info",
        )

    elif tabs == "rank":
        show_plotly(_chart_grouped(
            models,
            ["ic", "rank_ic", "icir", "rank_icir"],
            ["IC", "RankIC", "ICIR", "RankICIR"],
            tr("相关性与信息比率", "Correlation & information ratios"),
        ))
        show_plotly(_chart_ranking_bars(models, "precision_at_k", "Precision@K"))

    elif tabs == "return":
        show_plotly(_chart_grouped(
            models,
            ["annual_return", "sharpe"],
            [tr("年化收益", "Annual Return"), "Sharpe"],
            tr("Top-K 组合收益", "Top-K portfolio returns"),
        ))
        show_plotly(_chart_ranking_bars(models, "max_drawdown", tr("最大回撤", "Max Drawdown")))
        st.caption(tr(
            "回撤越低越好；记分板切换到年化/Sharpe 可看收益侧排名。",
            "Lower drawdown is better; switch the scoreboard to return/Sharpe for upside ranking.",
        ))

    elif tabs == "stability":
        series_fig = _chart_ic_series(data.get("ic_series") or {}, models)
        seed_fig = _chart_seed_stability((data.get("seed_stability") or {}).get("stockmixer") or [])
        if series_fig is not None:
            show_plotly(series_fig)
        else:
            alert_row(
                tr(
                    "未找到逐日预测帧，无法绘制滚动 RankIC。摘要指标仍可在明细表查看。",
                    "Daily prediction frames not found; rolling RankIC unavailable. Summary metrics remain in the table.",
                ),
                level="warn",
            )
        if seed_fig is not None:
            left, right = st.columns([1.2, 1], gap="large")
            with left:
                show_plotly(seed_fig)
            with right:
                coverage = pd.DataFrame([
                    {
                        tr("模型", "Model"): model["label"],
                        tr("交易日", "Days"): _metric_value(model, "n_days"),
                        tr("样本数", "Pairs"): _metric_value(model, "n_pairs"),
                        "RankICIR": _metric_value(model, "rank_icir"),
                    }
                    for model in models
                ])
                section_title(tr("覆盖与稳定性摘要", "Coverage & stability"), "COVERAGE")
                st.dataframe(coverage, hide_index=True, width="stretch")
        else:
            coverage = pd.DataFrame([
                {
                    tr("模型", "Model"): model["label"],
                    tr("交易日", "Days"): _metric_value(model, "n_days"),
                    tr("样本数", "Pairs"): _metric_value(model, "n_pairs"),
                    "RankICIR": _metric_value(model, "rank_icir"),
                }
                for model in models
            ])
            st.dataframe(coverage, hide_index=True, width="stretch")

    else:
        head_l, head_r = st.columns([4, 1], vertical_alignment="center")
        with head_l:
            section_title(tr("指标明细", "Metric details"), "COMMON UNIVERSE")
        table = _detail_table(models)
        with head_r:
            st.download_button(
                tr("导出 CSV", "Export CSV"),
                data=table.to_csv(index=False).encode("utf-8-sig"),
                file_name="model_benchmark.csv",
                mime="text/csv",
                width="stretch",
            )
        try:
            st.dataframe(_highlight_best(table), width="stretch", hide_index=True)
        except Exception:
            st.dataframe(table, width="stretch", hide_index=True)

    _meta_expander(data, models)
