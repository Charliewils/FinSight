"""每日 Alpha 推荐 — 排行榜 + 查股票排名。"""
from __future__ import annotations

from html import escape

import pandas as pd
import streamlit as st

from frontend.api_client import get
from frontend.i18n import tr
from frontend.ui import alert_row, empty_state, page_header
from frontend.ui.agent_context import set_agent_context
from frontend.ui.icons import lucide

_BACKEND_LABELS = {
    "lightgbm": "LightGBM",
    "sklearn_hgb": "HistGBM",
    "stockmixer": "StockMixer",
}

# 向后端多取一些，便于搜索全池排名（实际只会返回当日股票池大小）
_POOL_FETCH_K = 800


def _render_html(markup: str) -> None:
    compact = "".join(line.strip() for line in markup.splitlines())
    st.markdown(compact, unsafe_allow_html=True)


def _deployable_models() -> list[dict]:
    """可在「每日 Alpha 推荐」里选择的模型：排除仅供模型实验室对比的实验性模型。"""
    try:
        models = get("/models").get("models") or []
    except Exception:
        return []
    return [m for m in models if m.get("servable") is not False]


def _conf_label(confidence: float) -> tuple[str, str]:
    if confidence >= 0.85:
        return tr("高", "High"), "high"
    if confidence >= 0.70:
        return tr("中", "Mid"), "mid"
    return tr("低", "Low"), "low"


def _strength_widths(scores: list[float]) -> list[float]:
    """把 α 分数映射到 18–100% 的条宽，突出相对强弱。"""
    if not scores:
        return []
    lo, hi = min(scores), max(scores)
    span = hi - lo
    if span <= 1e-12:
        return [72.0] * len(scores)
    return [18.0 + 82.0 * ((s - lo) / span) for s in scores]


def _strength_index(width: float) -> int:
    """条宽 18–100 → 可读的 0–100 领先分。"""
    return max(0, min(100, int(round((float(width) - 18.0) / 82.0 * 100))))


def _annotate(df: pd.DataFrame) -> pd.DataFrame:
    """为全池结果补上稳定名次（按返回顺序，已是 α 降序）。"""
    out = df.copy().reset_index(drop=True)
    out["rank"] = out.index + 1
    return out


def _meta_strip(data: dict, n_picks: int) -> None:
    backend = _BACKEND_LABELS.get(str(data.get("backend")), str(data.get("backend") or "—"))
    items = [
        (tr("交易日", "As of"), str(data.get("date") or "—")),
        (tr("引擎", "Engine"), backend),
        (tr("股票池", "Universe"), f"{data.get('n_universe', 0)} {tr('只', 'names')}"),
        (tr("推荐榜", "Shortlist"), f"Top {n_picks}"),
    ]
    cells = "".join(
        f'<div class="dp-meta__cell"><span>{escape(k)}</span><strong>{escape(v)}</strong></div>'
        for k, v in items
    )
    _render_html(f'<div class="dp-meta">{cells}</div>')


def _legend() -> None:
    items = [
        (
            tr("名次", "Rank"),
            tr("模型给股票池打分后的排序位置，#1 最看好。",
               "Model rank in today’s universe; #1 is the top pick."),
        ),
        (
            tr("领先分", "Lead score"),
            tr("本页推荐榜内的相对强弱，0–100；100 表示榜内最强，不是预测涨跌幅。",
               "Relative strength within this shortlist, 0–100. 100 = strongest here, not a return forecast."),
        ),
        (
            tr("把握", "Conviction"),
            tr("信号是否够突出：高=分数明显偏离平均，更不像噪声；低=与均值接近。",
               "How distinct the signal is: High = clearly above average; Low = close to the mean."),
        ),
    ]
    cards = "".join(
        f'<div class="dp-legend__item"><strong>{escape(title)}</strong><p>{escape(body)}</p></div>'
        for title, body in items
    )
    _render_html(
        f"""
        <aside class="dp-legend">
          <div class="dp-legend__title">
            {lucide("help-circle", 14)}
            <span>{tr("排名指标解释", "How to read the numbers")}</span>
          </div>
          <div class="dp-legend__grid">{cards}</div>
        </aside>
        """
    )


def _match_stocks(pool: pd.DataFrame, query: str) -> pd.DataFrame:
    q = query.strip().lower().replace(" ", "")
    if not q or pool.empty:
        return pool.iloc[0:0]
    name = pool["name"].astype(str).str.lower()
    code = pool["ts_code"].astype(str).str.lower()
    code_num = code.str.replace(r"\.(sh|sz|bj)$", "", regex=True)
    mask = name.str.contains(q, regex=False) | code.str.contains(q, regex=False) | code_num.str.contains(q, regex=False)
    return pool.loc[mask].head(6)


def _search_result_card(row: pd.Series, *, display_k: int, n_universe: int) -> str:
    name = escape(str(row.get("name") or row.get("ts_code") or "—"))
    code = escape(str(row.get("ts_code") or "—"))
    rank = int(row["rank"])
    conf_text, conf_tone = _conf_label(float(row.get("confidence") or 0))
    in_shortlist = rank <= display_k
    if in_shortlist:
        badge = tr(f"已进推荐榜 · 第 {rank} 名", f"On shortlist · #{rank}")
        badge_cls = "dp-find__badge--in"
        detail = tr(
            f"在今日 {n_universe} 只股票池中排第 {rank}，已进入 Top {display_k} 推荐短名单。",
            f"Ranked #{rank} of {n_universe} in today’s universe, and inside the Top {display_k} shortlist.",
        )
    else:
        badge = tr(f"未进 Top {display_k} 推荐榜", f"Outside Top {display_k}")
        badge_cls = "dp-find__badge--out"
        detail = tr(
            f"在今日 {n_universe} 只股票池中排第 {rank}，尚未进入 Top {display_k} 推荐短名单。",
            f"Ranked #{rank} of {n_universe} in today’s universe, outside the Top {display_k} shortlist.",
        )
    return f"""
      <article class="dp-find__card">
        <div class="dp-find__rank">#{rank}</div>
        <div class="dp-find__main">
          <div class="dp-find__title">
            <h3>{name}</h3>
            <code>{code}</code>
            <span class="dp-find__badge {badge_cls}">{escape(badge)}</span>
          </div>
          <p class="dp-find__line">{escape(detail)}</p>
          <p class="dp-find__line">
            {tr("把握", "Conviction")}
            <span class="dp-conf dp-conf--{conf_tone}">{escape(conf_text)}</span>
            <span class="dp-find__hint">（{tr("信号是否够突出", "how distinct the signal is")}）</span>
          </p>
        </div>
      </article>
    """


def _render_search(pool: pd.DataFrame, *, display_k: int, n_universe: int) -> None:
    _render_html(
        f"""
        <section class="dp-find">
          <div class="dp-find__head">
            <div class="dp-find__icon">{lucide("search", 18)}</div>
            <div>
              <p class="dp-find__eyebrow">{tr("快速查找", "Quick lookup")}</p>
              <h2>{tr("搜搜某只股票的今日排名", "get today's stock rank")}</h2>
              <p class="dp-find__sub">{tr(
                  "输入股票名称或代码（如 贵州茅台 / 600519），查看它在今日股票池中的排名。",
                  "Enter a name or ticker (e.g. Kweichow Moutai / 600519) to see today’s universe rank.",
              )}</p>
            </div>
          </div>
        </section>
        """
    )
    query = st.text_input(
        tr("搜索股票", "Search stock"),
        placeholder=tr("名称或代码，例如：中国国航 / 601111", "Name or ticker, e.g. Air China / 601111"),
        key="dp_stock_search",
        label_visibility="collapsed",
    )
    q = (query or "").strip()
    if not q:
        st.caption(tr(
            "下方是今日推荐短名单；若股票不在短名单里，搜索仍可查到全池名次。",
            "Below is today’s shortlist; search still finds the full-universe rank if it’s outside the list.",
        ))
        return

    hits = _match_stocks(pool, q)
    if hits.empty:
        _render_html(
            f"""
            <div class="dp-find__empty">
              {lucide("circle-alert", 16)}
              <div>
                <strong>{tr("没有匹配结果", "No matches")}</strong>
                <p>{tr(
                    f"「{escape(q)}」不在今日股票池（{n_universe} 只）里，或名称/代码写法不同。可试代码数字，如 601111。",
                    f"“{escape(q)}” is not in today’s universe ({n_universe} names), or the spelling differs. Try the numeric code, e.g. 601111.",
                )}</p>
              </div>
            </div>
            """
        )
        return

    cards = "".join(
        _search_result_card(row, display_k=display_k, n_universe=n_universe)
        for _, row in hits.iterrows()
    )
    more = ""
    if len(hits) >= 6:
        more = f'<p class="dp-find__more">{tr("仅显示前 6 条匹配，请把关键词写得更具体。", "Showing the first 6 matches — try a more specific query.")}</p>'
    _render_html(f'<div class="dp-find__results">{cards}{more}</div>')


def _podium_card(row: dict, rank: int, width: float, lead: int) -> str:
    name = escape(str(row.get("name") or row.get("ts_code") or "—"))
    code = escape(str(row.get("ts_code") or "—"))
    conf_text, conf_tone = _conf_label(float(row.get("confidence") or 0))
    tone = ("gold", "silver", "bronze")[rank - 1]
    return f"""
      <article class="dp-podium__card dp-podium__card--{tone}">
        <div class="dp-podium__rank">#{rank}</div>
        <div class="dp-podium__body">
          <h3>{name}</h3>
          <code>{code}</code>
          <div class="dp-podium__bar"><span style="width:{width:.0f}%"></span></div>
          <div class="dp-podium__foot">
            <span class="dp-podium__signal">{tr("领先分", "Lead")} {lead}</span>
            <span class="dp-conf dp-conf--{conf_tone}" title="{escape(tr('把握：信号是否够突出', 'Conviction: how distinct the signal is'))}">{escape(tr("把握", "Conv."))} {escape(conf_text)}</span>
          </div>
        </div>
      </article>
    """


def _ladder_row(row: dict, rank: int, width: float, lead: int) -> str:
    name = escape(str(row.get("name") or row.get("ts_code") or "—"))
    code = escape(str(row.get("ts_code") or "—"))
    conf_text, conf_tone = _conf_label(float(row.get("confidence") or 0))
    return f"""
      <div class="dp-rung" role="row">
        <span class="dp-rung__rank">{rank:02d}</span>
        <div class="dp-rung__id">
          <strong>{name}</strong>
          <code>{code}</code>
        </div>
        <div class="dp-rung__track">
          <div class="dp-rung__bar"><span style="width:{width:.0f}%"></span></div>
        </div>
        <span class="dp-rung__signal">{lead}</span>
        <span class="dp-conf dp-conf--{conf_tone}">{escape(conf_text)}</span>
      </div>
    """


def _render_board(display: pd.DataFrame) -> None:
    rows = display.to_dict("records")
    top3 = rows[:3]
    rest = rows[3:]
    podium_html = "".join(
        _podium_card(row, int(row["rank"]), float(row["bar_width"]), int(row["lead_score"]))
        for row in top3
    )
    rest_rows = "".join(
        _ladder_row(row, int(row["rank"]), float(row["bar_width"]), int(row["lead_score"]))
        for row in rest
    )
    ladder_block = ""
    if rest_rows:
        ladder_block = f"""
          <div class="dp-ladder-wrap">
            <div class="dp-ladder" role="table">
              <div class="dp-ladder__cols" role="row">
                <span>{tr("名次", "Rank")}</span>
                <span>{tr("股票", "Stock")}</span>
                <span>{tr("相对强弱", "Relative strength")}</span>
                <span>{tr("领先分", "Lead")}</span>
                <span>{tr("把握", "Conv.")}</span>
              </div>
              <div class="dp-ladder__list">{rest_rows}</div>
            </div>
          </div>
        """

    head_hint = tr(
        "按模型分数从高到低排列。领先分只比较本榜内差距，不是涨跌预测。",
        "Sorted by model score. Lead score compares gaps inside this list — not a return forecast.",
    )

    _render_html(
        f"""
        <section class="dp-board">
          <header class="dp-board__head">
            <div>
              <p class="dp-board__eyebrow">{tr("今日推荐短名单", "Today’s shortlist")}</p>
              <h2>{tr("Alpha 排行榜", "Alpha Leaderboard")}</h2>
              <p class="dp-board__sub">{escape(head_hint)}</p>
            </div>
            <div class="dp-board__badge">
              {lucide("trophy", 16)}
              <span>TOP {len(rows)}</span>
            </div>
          </header>
          <div class="dp-podium">{podium_html}</div>
          {ladder_block}
        </section>
        """
    )


def _render_explain_body(df: pd.DataFrame, selected: str | None, backend: str | None) -> None:
    st.caption(tr(
        "选择一只股票，查看模型认为推动其排名的主要特征（偏研究用途）。",
        "Pick a stock to inspect features that drove its ranking (research-oriented).",
    ))
    code = st.selectbox(
        tr("股票", "Stock"),
        df["ts_code"].tolist(),
        format_func=lambda c: f"{df.loc[df['ts_code'] == c, 'name'].iloc[0]}  ·  {c}",
        label_visibility="collapsed",
    )
    if not code:
        return
    try:
        explain_query = f"/alpha/explain/{code}"
        if selected:
            explain_query += f"?model_id={selected}"
        exp = get(explain_query)
        importance_label = (
            tr("梯度重要性", "Gradient Importance")
            if backend == "stockmixer"
            else tr("全局重要性", "Global Importance")
        )
        edf = pd.DataFrame(exp["features"]).rename(columns={
            "name": tr("特征", "Feature"),
            "value": tr("特征值", "Value"),
            "importance": importance_label,
            "contribution": tr("贡献度", "Contribution"),
        })
        st.dataframe(edf, hide_index=True, width="stretch")
    except Exception as exc:
        st.caption(tr(f"解释暂不可用：{exc}", f"Explanation is unavailable: {exc}"))


def render():
    page_header(
        tr("每日股票推荐", "Daily Stock Recommendations"),
        tr("先查一只股票排第几，再浏览今日推荐短名单。",
           "Look up a stock’s rank, then browse today’s shortlist."),
        eyebrow="Panel · Recommendations Desk",
        icon="zap",
        status=tr("今日排序", "DAILY LADDER"),
    )

    models = _deployable_models()
    c1, c2 = st.columns([3, 1], gap="medium")
    with c1:
        if models:
            options = [m["model_id"] for m in models]
            labels = {
                m["model_id"]: _BACKEND_LABELS.get(
                    m.get("backend"),
                    m.get("type", m.get("backend", m["model_id"])),
                )
                for m in models
            }
            preferred = next(
                (m["model_id"] for m in models if str(m.get("backend", "")).startswith("stockmixer")),
                options[0],
            )
            default_idx = options.index(preferred) if preferred in options else 0
            selected = st.selectbox(
                tr("推荐模型", "Model"),
                options,
                index=default_idx,
                format_func=lambda mid: labels.get(mid, mid),
            )
        else:
            selected = None
            st.caption(tr(
                "暂无可用模型列表，将使用后端默认激活模型。",
                "No model list available; falling back to the backend's active model.",
            ))
    with c2:
        top_k = st.number_input(tr("短名单长度", "Shortlist size"), 5, 50, 15, 1)

    query = f"/alpha/daily_picks?top_k={_POOL_FETCH_K}"
    if selected:
        query += f"&model_id={selected}"
    try:
        data = get(query)
    except Exception as exc:
        empty_state(
            tr("获取推荐失败", "Unable to load recommendations"),
            tr(f"{exc} — 请先执行 fetch_universe → train_lgbm（或 deploy_stockmixer）。",
               f"{exc} — Run fetch_universe → train_lgbm (or deploy_stockmixer) first."),
            icon="circle-alert",
        )
        return

    if data.get("stub"):
        alert_row(tr("仍为示例数据", "Demo data is still in use"), level="warn")

    pool = _annotate(pd.DataFrame(data.get("picks") or []))
    if pool.empty:
        empty_state(
            tr("无推荐结果", "No recommendations"),
            tr("调整短名单长度或重新训练模型后再试。",
               "Adjust shortlist size or retrain the model, then try again."),
            icon="sparkles",
        )
        return

    display_k = min(int(top_k), len(pool))
    n_universe = int(data.get("n_universe") or len(pool))
    display = pool.head(display_k).copy()
    # 领先分按「短名单内」重新归一，避免被全池尾部拉平
    display_widths = _strength_widths([float(v) for v in display["alpha_score"].tolist()])
    display["bar_width"] = display_widths
    display["lead_score"] = [_strength_index(w) for w in display_widths]

    top_records = display.head(5).to_dict("records")
    focus_symbol = None
    # 若搜索框只有唯一匹配，当作当前焦点股票
    q = str(st.session_state.get("dp_stock_search") or "").strip()
    if q:
        hits = _match_stocks(pool, q)
        if len(hits) == 1:
            focus_symbol = str(hits.iloc[0]["ts_code"])
    if not focus_symbol and top_records:
        focus_symbol = str(top_records[0].get("ts_code") or "")

    set_agent_context({
        "page": "daily_alpha",
        "as_of": data.get("date"),
        "model_id": selected or data.get("model_id"),
        "backend": data.get("backend"),
        "n_universe": n_universe,
        "focus_symbol": focus_symbol,
        "top_picks": [
            {
                "rank": int(r.get("rank") or i + 1),
                "ts_code": r.get("ts_code"),
                "name": r.get("name"),
                "alpha_score": float(r.get("alpha_score") or 0),
                "confidence": float(r.get("confidence") or 0),
            }
            for i, r in enumerate(top_records)
        ],
    })

    _render_search(pool, display_k=display_k, n_universe=n_universe)
    _legend()
    _meta_strip(data, display_k)
    _render_board(display)

    backend_name = _BACKEND_LABELS.get(str(data.get("backend")), str(data.get("backend") or "模型"))
    with st.expander(tr("进阶：特征贡献", "Advanced: feature contribution"), expanded=False):
        st.caption(tr(
            f"名次来自 {backend_name} 对全池的打分排序。"
            f"{'树模型可能把特征相近的股票打到同一叶子，前列或出现并列。' if data.get('backend') != 'stockmixer' else ''}",
            f"Ranks come from {backend_name} scores over the full universe."
            f"{' Tree models may assign similar stocks to the same leaf, so ties can appear near the top.' if data.get('backend') != 'stockmixer' else ''}",
        ))
        _render_explain_body(display, selected, data.get("backend"))
