"""模型实验室：触发训练、展示 IC/RankIC/回测曲线、模型列表。"""
import pandas as pd
import plotly.express as px
import streamlit as st

from frontend.api_client import ApiError, get, post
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
        "模型实验室",
        "量价 Alpha158 子集 + LightGBM（缺 libomp 时自动回退 HistGBM）。",
        eyebrow="Panel · Research Lab",
        icon="flask-conical",
        status="TRAINING DESK",
    )

    try:
        models = get("/models")
    except Exception as exc:
        empty_state("后端未启动或接口异常", str(exc), icon="circle-alert")
        return

    mlist = models.get("models") or []
    if mlist:
        df = pd.DataFrame(mlist)
        show_cols = [c for c in [
            "model_id", "type", "backend", "ic", "rank_ic",
            "icir", "annual_return", "sharpe", "max_drawdown",
            "trained_at", "status", "n_stocks",
        ] if c in df.columns]
        view = df[show_cols].rename(columns={
            "model_id": "模型ID", "type": "类型", "backend": "后端",
            "ic": "IC", "rank_ic": "RankIC", "icir": "ICIR",
            "annual_return": "年化收益", "sharpe": "Sharpe",
            "max_drawdown": "最大回撤", "trained_at": "训练时间",
            "status": "状态", "n_stocks": "股票数",
        })
        for col in ["IC", "RankIC", "年化收益", "最大回撤"]:
            if col in view.columns:
                view[col] = view[col].map(lambda x: f"{x:.2%}" if pd.notna(x) else "-")
        if "Sharpe" in view.columns:
            view["Sharpe"] = view["Sharpe"].map(
                lambda x: f"{x:.2f}" if pd.notna(x) else "-")
        if "ICIR" in view.columns:
            view["ICIR"] = view["ICIR"].map(
                lambda x: f"{x:.2f}" if pd.notna(x) else "-")

        best = mlist[0]
        metric_grid([
            {"label": "已注册模型", "value": str(len(mlist)),
             "icon": "cpu", "tone": "signal"},
            {"label": "当前部署", "value": str(models.get("active") or "无"),
             "icon": "zap", "tone": "bid" if models.get("active") else ""},
            {"label": "最新 RankIC", "value": (
                f"{best.get('rank_ic'):.2%}" if best.get("rank_ic") is not None else "—"
            ), "icon": "activity"},
            {"label": "最新 Sharpe", "value": (
                f"{best.get('sharpe'):.2f}" if best.get("sharpe") is not None else "—"
            ), "icon": "line-chart", "tone": "signal"},
        ])
        section_title("已注册模型", "REGISTRY")
        st.dataframe(view, hide_index=True, use_container_width=True)
        ticker_bar([("ACTIVE", str(models.get("active") or "无"))])
    else:
        empty_state(
            "尚无已训练模型",
            "请先拉取行情，再在下方启动训练。",
            icon="flask-conical",
        )

    section_title("训练 LightGBM", "JOB CONTROL")
    c1, c2 = st.columns(2)
    max_stocks = c1.number_input("股票池上限（0=全部已下载）", 0, 300, 80, 10)
    top_k = c2.number_input("回测 Top-K", 5, 50, 30, 5)

    col_a, col_b = st.columns(2)
    if col_a.button("开始训练", type="primary"):
        try:
            post("/models/train", json={
                "max_stocks": int(max_stocks) or None,
                "top_k": int(top_k),
            })
            st.success("训练已在后台启动，请稍候刷新进度")
        except ApiError as exc:
            st.error(str(exc))

    if col_b.button("刷新进度 / 结果"):
        st.rerun()

    try:
        status = get("/models/train/status")
    except Exception:
        status = {"status": "idle"}

    st.progress(float(status.get("progress") or 0))
    st.write(f"状态：`{status.get('status')}` — {status.get('message', '')}")

    result = status.get("result")
    if result and status.get("status") == "done":
        m = result["metrics"]
        metric_grid([
            {"label": "RankIC", "value": f"{m.get('rank_ic_mean', 0):.2%}",
             "icon": "activity", "tone": "bid"},
            {"label": "ICIR", "value": f"{m.get('rank_icir', 0):.2f}",
             "icon": "radar", "tone": "signal"},
            {"label": "年化收益", "value": f"{m.get('annual_return', 0):.1%}",
             "icon": "trending-up", "tone": "bid"},
            {"label": "Sharpe", "value": f"{m.get('sharpe', 0):.2f}",
             "icon": "line-chart"},
        ])
        curve = result.get("nav_curve") or []
        if curve:
            cdf = pd.DataFrame(curve)
            fig = px.line(cdf, x="date", y="nav", title="OOS TopK 净值曲线")
            fig.update_traces(line_color=PLOTLY_COLORS["primary"])
            fig.update_layout(**plotly_layout(height=360))
            show_plotly(fig)

    section_title("数据准备", "CLI")
    st.markdown(
        "**终端执行**：\n"
        "```bash\n"
        ".venv/bin/python scripts/panel/fetch_universe.py --max 80\n"
        ".venv/bin/python scripts/panel/train_lgbm.py --max-stocks 80\n"
        "```\n"
        "macOS 若要用真正的 LightGBM：`brew install libomp` 后重启后端。"
    )
