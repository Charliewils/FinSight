"""Public market snapshot for the Panel market-overview page.

The upstream endpoints are public Eastmoney web APIs.  A short in-memory cache
keeps page refreshes polite and predictable; deterministic fallback data keeps
the dashboard usable when the public service is unavailable.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from copy import deepcopy
from datetime import datetime
from math import ceil
from threading import Lock
from time import monotonic
from typing import Any, Callable
from zoneinfo import ZoneInfo

import requests

_TZ = ZoneInfo("Asia/Shanghai")
_CACHE_TTL_SECONDS = 60
_CACHE_LOCK = Lock()
_CACHE: dict[str, Any] = {"expires_at": 0.0, "payload": None}

_HEADERS = {
    "Accept": "application/json, text/plain, */*",
    "Referer": "https://quote.eastmoney.com/",
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 Chrome/124.0 Safari/537.36"
    ),
}

_INDEX_SECIDS = (
    "1.000001",  # 上证指数
    "0.399001",  # 深证成指
    "1.000300",  # 沪深300
    "0.399006",  # 创业板指
    "1.000688",  # 科创50
)

_FALLBACK_INDICES = [
    {"code": "000001", "name": "上证指数", "value": 3245.6, "change": 13.6,
     "change_pct": 0.42, "amount": 0.0},
    {"code": "399001", "name": "深证成指", "value": 10182.3, "change": 31.1,
     "change_pct": 0.31, "amount": 0.0},
    {"code": "000300", "name": "沪深300", "value": 3890.1, "change": -5.8,
     "change_pct": -0.15, "amount": 0.0},
    {"code": "399006", "name": "创业板指", "value": 2101.8, "change": 21.4,
     "change_pct": 1.03, "amount": 0.0},
    {"code": "000688", "name": "科创50", "value": 1008.4, "change": 6.2,
     "change_pct": 0.62, "amount": 0.0},
]

_FALLBACK_SECTOR_CHANGES = [
    ("半导体", 2.48), ("通信设备", 2.06), ("电子化学品", 1.83),
    ("软件开发", 1.55), ("电池", 1.31), ("消费电子", 1.08),
    ("汽车零部件", 0.86), ("证券", 0.73), ("电网设备", 0.57),
    ("专用设备", 0.44), ("计算机设备", 0.32), ("光伏设备", 0.21),
    ("医疗器械", 0.12), ("银行", 0.06), ("保险", 0.01),
    ("家用电器", -0.08), ("食品饮料", -0.16), ("化学制药", -0.27),
    ("房地产开发", -0.39), ("建筑材料", -0.48), ("煤炭行业", -0.62),
    ("有色金属", -0.75), ("旅游酒店", -0.91), ("酿酒行业", -1.08),
    ("农牧饲渔", -1.24), ("贵金属", -1.41), ("航运港口", -1.57),
    ("能源金属", -1.72), ("中药", -1.88), ("教育", -2.04),
]


def _fallback_sectors() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    total = len(_FALLBACK_SECTOR_CHANGES)
    for index, (name, change_pct) in enumerate(_FALLBACK_SECTOR_CHANGES):
        members = 28 + (index * 7) % 74
        up_ratio = max(0.08, min(0.92, 0.5 + change_pct / 6))
        advancers = round(members * up_ratio)
        rows.append({
            "code": f"BK{9001 + index}",
            "sector": name,
            "value": 1000 + (total - index) * 13.7,
            "change_pct": change_pct,
            "turnover_rate": 1.1 + (index % 8) * 0.22,
            "market_cap": (total - index + 5) * 72_000_000_000,
            "net_inflow": change_pct * 180_000_000,
            "advancers": advancers,
            "decliners": members - advancers,
            "leader": "—",
            "leader_change_pct": None,
        })
    return rows


_FALLBACK_NEWS = [
    {
        "title": "公开新闻源暂时不可用，市场快讯将在连接恢复后自动更新",
        "summary": "行情页面仍可使用；当前行业与指数为内置降级快照。",
        "source": "FinSight",
        "published_at": "",
        "url": "",
        "category": "系统",
    }
]


def _as_float(value: Any, default: float = 0.0) -> float:
    try:
        if value in (None, "-", ""):
            return default
        return float(value)
    except (TypeError, ValueError):
        return default


def _as_int(value: Any, default: int = 0) -> int:
    try:
        if value in (None, "-", ""):
            return default
        return int(float(value))
    except (TypeError, ValueError):
        return default


def _request_json(url: str, params: dict[str, Any]) -> dict[str, Any]:
    last_error: Exception | None = None
    for _attempt in range(2):
        try:
            response = requests.get(
                url, params=params, headers=_HEADERS, timeout=(6.0, 10.0)
            )
            response.raise_for_status()
            payload = response.json()
            if not isinstance(payload, dict):
                raise ValueError("公开数据接口返回了非 JSON 对象")
            return payload
        except (requests.RequestException, ValueError) as exc:
            last_error = exc
    assert last_error is not None
    raise last_error


def _rows(value: Any) -> list[dict[str, Any]]:
    """Normalise Eastmoney's list-or-indexed-object response shape."""
    if isinstance(value, list):
        return [row for row in value if isinstance(row, dict)]
    if isinstance(value, dict):
        return [row for row in value.values() if isinstance(row, dict)]
    return []


def _fetch_indices() -> list[dict[str, Any]]:
    payload = _request_json(
        "https://push2.eastmoney.com/api/qt/ulist.np/get",
        {
            "fltt": 2,
            "invt": 2,
            "fields": "f2,f3,f4,f6,f12,f13,f14",
            "secids": ",".join(_INDEX_SECIDS),
        },
    )
    rows = _rows((payload.get("data") or {}).get("diff"))
    indices = [
        {
            "code": str(row.get("f12") or ""),
            "name": str(row.get("f14") or ""),
            "value": _as_float(row.get("f2")),
            "change_pct": _as_float(row.get("f3")),
            "change": _as_float(row.get("f4")),
            "amount": _as_float(row.get("f6")),
        }
        for row in rows
        if row.get("f14")
    ]
    if len(indices) < 3:
        raise ValueError("指数行情数量不足")
    order = {secid.split(".", 1)[1]: i for i, secid in enumerate(_INDEX_SECIDS)}
    return sorted(indices, key=lambda item: order.get(item["code"], 99))


def _fetch_sectors() -> list[dict[str, Any]]:
    url = "https://push2.eastmoney.com/api/qt/clist/get"
    page_size = 100  # the public endpoint silently caps a page at 100 rows
    base_params = {
        "pz": page_size,
        "po": 1,
        "np": 1,
        "ut": "bd1d9ddb04089700cf9c27f6f7426281",
        "fltt": 2,
        "invt": 2,
        "fid": "f3",
        "fs": "m:90 t:2 f:!50",
        "fields": (
            "f2,f3,f4,f8,f12,f14,f20,f62,f104,f105,f106,"
            "f128,f136"
        ),
    }

    def fetch_page(page: int) -> dict[str, Any]:
        return _request_json(url, {**base_params, "pn": page})

    payload = fetch_page(1)
    data = payload.get("data") or {}
    rows = _rows(data.get("diff"))
    total = _as_int(data.get("total"), len(rows))
    page_count = min(10, max(1, ceil(total / page_size)))
    if page_count > 1:
        with ThreadPoolExecutor(max_workers=min(2, page_count - 1)) as executor:
            futures = [executor.submit(fetch_page, page) for page in range(2, page_count + 1)]
            for future in as_completed(futures):
                rows.extend(_rows((future.result().get("data") or {}).get("diff")))

    # A retry or an upstream page overlap must not duplicate an industry.
    rows = list({str(row.get("f12") or row.get("f14")): row for row in rows}.values())
    sectors = [
        {
            "code": str(row.get("f12") or ""),
            "sector": str(row.get("f14") or ""),
            "value": _as_float(row.get("f2")),
            "change_pct": _as_float(row.get("f3")),
            "turnover_rate": _as_float(row.get("f8")),
            "market_cap": _as_float(row.get("f20")),
            "net_inflow": _as_float(row.get("f62")),
            "advancers": _as_int(row.get("f104")),
            "decliners": _as_int(row.get("f105")),
            "unchanged": _as_int(row.get("f106")),
            "leader": str(row.get("f128") or "—"),
            "leader_change_pct": (
                _as_float(row.get("f136"))
                if row.get("f136") not in (None, "-", "")
                else None
            ),
        }
        for row in rows
        if row.get("f14") and row.get("f3") not in (None, "-")
    ]
    if len(sectors) < 10:
        raise ValueError("行业行情数量不足")
    return sorted(sectors, key=lambda item: item["change_pct"], reverse=True)


def _normalise_news_url(value: Any) -> str:
    url = str(value or "").strip()
    if url.startswith("//"):
        return f"https:{url}"
    if url.startswith(("https://", "http://")):
        return url
    return ""


def _fetch_news() -> list[dict[str, Any]]:
    payload = _request_json(
        "https://np-listapi.eastmoney.com/comm/web/getNewsByColumns",
        {
            "client": "web",
            "biz": "web_news_col",
            "column": "350",
            "pageSize": 16,
            "page": 1,
            "req_trace": int(datetime.now().timestamp() * 1000),
        },
    )
    rows = _rows((payload.get("data") or {}).get("list"))
    news = []
    for row in rows:
        title = str(row.get("title") or "").strip()
        if not title:
            continue
        news.append({
            "title": title,
            "summary": str(row.get("summary") or "").strip(),
            "source": str(row.get("mediaName") or "东方财富").strip(),
            "published_at": str(
                row.get("showTime") or row.get("publishTime") or ""
            ).strip(),
            "url": _normalise_news_url(
                row.get("uniqueUrl") or row.get("url") or row.get("artUrl")
            ),
            "category": str(row.get("columnName") or "财经").strip(),
        })
    if not news:
        raise ValueError("新闻列表为空")
    return news


def _market_status(now: datetime) -> str:
    if now.weekday() >= 5:
        return "closed"
    minutes = now.hour * 60 + now.minute
    if 9 * 60 + 15 <= minutes < 9 * 60 + 30:
        return "pre_open"
    if 9 * 60 + 30 <= minutes < 11 * 60 + 30:
        return "trading"
    if 11 * 60 + 30 <= minutes < 13 * 60:
        return "lunch_break"
    if 13 * 60 <= minutes < 15 * 60:
        return "trading"
    return "closed"


def _add_sector_bands(sectors: list[dict[str, Any]]) -> None:
    for sector in sectors:
        change_pct = sector["change_pct"]
        if change_pct >= 0.5:
            sector["band"] = "leading"
        elif change_pct <= -0.5:
            sector["band"] = "lagging"
        else:
            sector["band"] = "steady"


def _summarise(sectors: list[dict[str, Any]]) -> tuple[dict[str, Any], int]:
    advancers = sum(item.get("advancers", 0) for item in sectors)
    decliners = sum(item.get("decliners", 0) for item in sectors)
    unchanged = sum(item.get("unchanged", 0) for item in sectors)
    total = advancers + decliners + unchanged
    up_ratio = advancers / total if total else 0.5
    average_change = (
        sum(item["change_pct"] for item in sectors) / len(sectors)
        if sectors else 0.0
    )
    sentiment = round(
        max(0, min(100, 50 + average_change * 9 + (up_ratio - 0.5) * 36))
    )
    return {
        "advancers": advancers,
        "decliners": decliners,
        "unchanged": unchanged,
        "up_ratio": round(up_ratio * 100, 1),
        "average_change_pct": round(average_change, 2),
        "leading_sectors": sum(s["band"] == "leading" for s in sectors),
        "steady_sectors": sum(s["band"] == "steady" for s in sectors),
        "lagging_sectors": sum(s["band"] == "lagging" for s in sectors),
    }, sentiment


def _safe_fetch(
    name: str,
    fetcher: Callable[[], list[dict[str, Any]]],
    fallback: list[dict[str, Any]],
) -> tuple[str, list[dict[str, Any]], str | None]:
    try:
        return name, fetcher(), None
    except Exception as exc:
        return name, deepcopy(fallback), f"{name}: {exc}"


def _build_snapshot() -> dict[str, Any]:
    now = datetime.now(_TZ)
    jobs = {
        "indices": (_fetch_indices, _FALLBACK_INDICES),
        "sectors": (_fetch_sectors, _fallback_sectors()),
        "news": (_fetch_news, _FALLBACK_NEWS),
    }
    results: dict[str, list[dict[str, Any]]] = {}
    warnings: list[str] = []
    with ThreadPoolExecutor(max_workers=3) as executor:
        futures = [
            executor.submit(_safe_fetch, name, fetcher, fallback)
            for name, (fetcher, fallback) in jobs.items()
        ]
        for future in as_completed(futures):
            name, rows, warning = future.result()
            results[name] = rows
            if warning:
                warnings.append(warning)

    sectors = results["sectors"]
    _add_sector_bands(sectors)
    breadth, sentiment = _summarise(sectors)
    is_fallback = bool(warnings)
    return {
        "stub": False,
        "indices": results["indices"],
        "sector_rotation": sectors,
        "news": results["news"],
        "breadth": breadth,
        "sentiment_index": sentiment,
        "market_status": _market_status(now),
        "as_of": now.isoformat(timespec="seconds"),
        "source": "东方财富公开行情 / 财经资讯",
        "is_fallback": is_fallback,
        "warnings": warnings,
    }


def get_market_overview(*, force_refresh: bool = False) -> dict[str, Any]:
    """Return a cached market snapshot assembled from public web data."""
    now = monotonic()
    with _CACHE_LOCK:
        payload = _CACHE.get("payload")
        if not force_refresh and payload is not None and now < _CACHE["expires_at"]:
            cached = deepcopy(payload)
            cached["cache_hit"] = True
            return cached

    snapshot = _build_snapshot()
    snapshot["cache_hit"] = False
    with _CACHE_LOCK:
        _CACHE["payload"] = deepcopy(snapshot)
        _CACHE["expires_at"] = monotonic() + _CACHE_TTL_SECONDS
    return snapshot
