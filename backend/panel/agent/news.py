"""个股新闻 / 公告搜索（受控工具，默认近 7 天）。"""
from __future__ import annotations

import json
import logging
import re
from datetime import datetime, timedelta
from typing import Any

logger = logging.getLogger(__name__)

_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/142.0.0.0 Safari/537.36"
)

_TRUSTED_MEDIA = {
    "上海证券报", "证券时报", "中国证券报", "证券日报",
    "第一财经", "财联社", "新华社", "央视新闻", "人民日报",
    "上交所", "深交所", "巨潮资讯", "东方财富",
}

_RUMOR_HINTS = ("或将", "据说", "有望", "传闻", "市场传言", "消息称", "或系")
_ANN_HINTS = ("公告", "披露", "报告", "决议", "分红", "权益分派", "回购")


def _strip_em(text: str) -> str:
    return re.sub(r"</?em>", "", text or "").replace("\u3000", " ").strip()


def _parse_dt(value: str | None) -> datetime | None:
    if not value:
        return None
    raw = str(value).strip()
    # 公告接口偶发 "2026-07-17 21:26:22:245"
    raw = re.sub(r":(\d{3})$", r".\1", raw)
    for fmt in (
        "%Y-%m-%d %H:%M:%S.%f",
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d %H:%M",
        "%Y-%m-%d",
        "%Y/%m/%d %H:%M:%S",
        "%Y/%m/%d",
    ):
        try:
            return datetime.strptime(raw[:26], fmt)
        except ValueError:
            continue
    return None


def _classify(title: str, source: str, *, is_announcement: bool) -> str:
    if is_announcement:
        return "company_announcement"
    t = title or ""
    if any(h in t for h in _ANN_HINTS) and ("公告" in t or source in {"巨潮资讯", "上交所", "深交所"}):
        return "company_announcement"
    if any(h in t for h in _RUMOR_HINTS):
        return "market_rumor"
    return "media_report"


def _plain_code(ts_code: str | None) -> str | None:
    if not ts_code:
        return None
    code = ts_code.strip().upper()
    if "." in code:
        code = code.split(".", 1)[0]
    if code.isdigit() and len(code) == 6:
        return code
    return None


def _http_get(url: str, *, params: dict | None = None, headers: dict | None = None):
    headers = dict(headers or {})
    # requests 对 header 值要求 latin-1；中文放 Referer 会炸
    ref = headers.get("Referer") or headers.get("referer")
    if ref is not None:
        try:
            ref.encode("latin-1")
        except UnicodeEncodeError:
            headers["Referer"] = "https://so.eastmoney.com/"
            headers.pop("referer", None)
    try:
        from curl_cffi import requests as cf_requests

        return cf_requests.get(
            url,
            params=params,
            headers=headers,
            timeout=20,
            impersonate="chrome",
        )
    except Exception:
        import requests

        return requests.get(url, params=params, headers=headers, timeout=20)


def _fetch_media_news(keyword: str, limit: int = 12) -> list[dict[str, Any]]:
    """东方财富搜索：keyword 可为股票代码或公司名。"""
    cb = "jQuery35101792940631092459_1764599530165"
    inner = {
        "uid": "",
        "keyword": keyword,
        "type": ["cmsArticleWebOld"],
        "client": "web",
        "clientType": "web",
        "clientVersion": "curr",
        "param": {
            "cmsArticleWebOld": {
                "searchScope": "default",
                "sort": "default",
                "pageIndex": 1,
                "pageSize": limit,
                "preTag": "<em>",
                "postTag": "</em>",
            }
        },
    }
    resp = _http_get(
        "https://search-api-web.eastmoney.com/search/jsonp",
        params={"cb": cb, "param": json.dumps(inner, ensure_ascii=False), "_": "1"},
        headers={
            "User-Agent": _UA,
            "Referer": "https://so.eastmoney.com/",
        },
    )
    text = resp.text
    if text.startswith(cb + "(") and text.endswith(")"):
        payload = json.loads(text[len(cb) + 1 : -1])
    else:
        payload = json.loads(text)
    rows = ((payload.get("result") or {}).get("cmsArticleWebOld") or [])
    out: list[dict[str, Any]] = []
    for row in rows:
        title = _strip_em(str(row.get("title") or ""))
        if not title:
            continue
        code = str(row.get("code") or "").strip()
        url = f"https://finance.eastmoney.com/a/{code}.html" if code else ""
        source = str(row.get("mediaName") or "东方财富").strip() or "东方财富"
        published = str(row.get("date") or "").strip()
        summary = _strip_em(str(row.get("content") or ""))[:180]
        out.append({
            "title": title,
            "published_at": published,
            "source": source,
            "url": url,
            "summary": summary,
            "category": _classify(title, source, is_announcement=False),
            "trusted": source in _TRUSTED_MEDIA,
        })
    return out


def _fetch_announcements(stock_code: str, limit: int = 10) -> list[dict[str, Any]]:
    resp = _http_get(
        "https://np-anotice-stock.eastmoney.com/api/security/ann",
        params={
            "sr": -1,
            "page_size": limit,
            "page_index": 1,
            "ann_type": "A",
            "client_source": "web",
            "stock_list": stock_code,
            "f_node": "0",
            "s_node": "0",
        },
        headers={"User-Agent": _UA},
    )
    rows = ((resp.json().get("data") or {}).get("list") or [])
    out: list[dict[str, Any]] = []
    for row in rows:
        title = str(row.get("title") or "").strip()
        if not title:
            continue
        art = str(row.get("art_code") or "").strip()
        published = str(row.get("display_time") or row.get("notice_date") or "").strip()
        cols = row.get("columns") or []
        col_name = ""
        if cols and isinstance(cols[0], dict):
            col_name = str(cols[0].get("column_name") or "")
        out.append({
            "title": title,
            "published_at": published,
            "source": "公司公告",
            "url": f"https://data.eastmoney.com/notices/detail/{stock_code}/{art}.html" if art else "",
            "summary": col_name or "交易所/公司公告",
            "category": "company_announcement",
            "trusted": True,
        })
    return out


def _within_days(item: dict[str, Any], days: int, now: datetime) -> bool:
    dt = _parse_dt(item.get("published_at"))
    if dt is None:
        return False
    return dt >= now - timedelta(days=days)


def _resolve_code_from_name(company_name: str) -> str | None:
    """用本地成分股/基础信息把公司名解析成 6 位代码。"""
    name = (company_name or "").strip()
    if not name:
        return None
    try:
        from backend.panel.predict.universe import load_constituents

        cons = load_constituents()
        # 精确或包含匹配
        exact = cons[cons["name"] == name]
        if exact.empty:
            exact = cons[cons["name"].astype(str).str.contains(name, regex=False)]
        if not exact.empty:
            code = str(exact.iloc[0]["ts_code"]).split(".")[0]
            if code.isdigit() and len(code) == 6:
                return code
    except Exception:
        pass
    try:
        from backend import data_service

        # 尝试用常见代码探测名称（仅当 name 很短时跳过）
        info = data_service.get_stock_info([])  # may return empty
        if info is not None and not getattr(info, "empty", True):
            hit = info[info["name"] == name]
            if not hit.empty:
                return str(hit.iloc[0]["ts_code"]).split(".")[0]
    except Exception:
        pass
    return None


def search_stock_news(
    *,
    symbol: str | None = None,
    company_name: str | None = None,
    days: int = 7,
    limit: int = 8,
) -> dict[str, Any]:
    """搜索词：股票代码或公司名任一即可。

    返回统一字段：title / published_at / source / url / summary / category
    category ∈ company_announcement | media_report | market_rumor
    """
    days = max(1, min(int(days or 7), 30))
    limit = max(1, min(int(limit or 8), 20))
    code = _plain_code(symbol)
    name = (company_name or "").strip() or None
    if not code and name:
        code = _resolve_code_from_name(name)
    if not code and not name:
        return {
            "status": "error",
            "error": "请提供股票代码或公司名称之一",
            "items": [],
            "as_of": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "source": "Eastmoney",
        }

    keyword = code or name or ""
    items: list[dict[str, Any]] = []
    errors: list[str] = []

    # 媒体新闻：优先用公司名（语义更好），否则用代码
    media_kw = name or code or keyword
    try:
        items.extend(_fetch_media_news(media_kw, limit=max(limit, 10)))
    except Exception as exc:
        logger.warning("媒体新闻搜索失败: %s", exc)
        errors.append(f"media:{exc}")
        if media_kw != keyword:
            try:
                items.extend(_fetch_media_news(keyword, limit=max(limit, 10)))
            except Exception as exc2:
                errors.append(f"media2:{exc2}")

    if code:
        try:
            items.extend(_fetch_announcements(code, limit=max(limit, 8)))
        except Exception as exc:
            logger.warning("公告搜索失败: %s", exc)
            errors.append(f"ann:{exc}")

    now = datetime.now()
    filtered = [it for it in items if _within_days(it, days, now)]

    # 去重：标题归一化
    seen: set[str] = set()
    unique: list[dict[str, Any]] = []
    for it in filtered:
        key = re.sub(r"\s+", "", it["title"])
        if key in seen:
            continue
        seen.add(key)
        unique.append(it)

    # 排序：公告优先，可信媒体次之，再按时间
    def sort_key(it: dict[str, Any]):
        dt = _parse_dt(it.get("published_at")) or datetime.min
        cat_rank = 0 if it["category"] == "company_announcement" else (
            1 if it.get("trusted") else 2
        )
        rumor_penalty = 3 if it["category"] == "market_rumor" else 0
        return (cat_rank + rumor_penalty, -dt.timestamp())

    unique.sort(key=sort_key)
    unique = unique[:limit]

    # 规范化发布时间字符串
    for it in unique:
        dt = _parse_dt(it.get("published_at"))
        if dt:
            it["published_at"] = dt.strftime("%Y-%m-%d %H:%M:%S")
        it.pop("trusted", None)

    return {
        "status": "success" if unique or not errors else "error",
        "query": {"symbol": code, "company_name": name, "keyword": keyword, "days": days},
        "items": unique,
        "n_items": len(unique),
        "as_of": now.strftime("%Y-%m-%d %H:%M:%S"),
        "source": "Eastmoney",
        "note": "每条均含发布时间；请勿把旧新闻描述成今天。",
        "errors": errors or None,
    }
