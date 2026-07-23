"""宽基股票池：沪深300 成分股 OHLCV 拉取（akshare）与 Parquet 存储。"""
from __future__ import annotations

import json
import logging
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import pandas as pd

from backend.config import PREDICT_START_DATE, UNIVERSE_DIR
from backend.panel.config import PANEL_STOCK_LIMIT

logger = logging.getLogger(__name__)

UNIVERSE_META = UNIVERSE_DIR / "csi300_meta.json"
OHLCV_DIR = UNIVERSE_DIR / "ohlcv"
OHLCV_DIR.mkdir(parents=True, exist_ok=True)


def to_ts_code(symbol: str, exchange: str | None = None) -> str:
    """6 位代码 → ts_code（如 600519.SH）。"""
    s = str(symbol).zfill(6)
    if exchange:
        ex = "SH" if "上海" in exchange or exchange.upper() in {"SH", "SSE"} else "SZ"
        return f"{s}.{ex}"
    if s.startswith(("5", "6", "9")):
        return f"{s}.SH"
    return f"{s}.SZ"


def fetch_csi300_constituents() -> pd.DataFrame:
    """拉取沪深300 最新成分股列表。"""
    import akshare as ak

    df = ak.index_stock_cons_csindex(symbol="000300")
    # 中证接口固定列：成分券代码 / 成分券名称 / 交易所（避免「代码」匹配到指数代码）
    rename = {}
    for c in df.columns:
        if c in ("成分券代码", "品种代码") or c.lower() == "con_code":
            rename[c] = "symbol"
        elif c in ("成分券名称", "品种名称") or c.lower() == "con_name":
            rename[c] = "name"
        elif c == "交易所" or c.lower() == "exchange":
            rename[c] = "exchange"
    df = df.rename(columns=rename)
    if "symbol" not in df.columns:
        raise RuntimeError(f"无法解析成分股列: {list(df.columns)}")
    df["symbol"] = df["symbol"].astype(str).str.zfill(6)
    df["ts_code"] = [
        to_ts_code(sym, ex if "exchange" in df.columns else None)
        for sym, ex in zip(df["symbol"], df["exchange"] if "exchange" in df.columns
                           else [None] * len(df))
    ]
    if "name" not in df.columns:
        df["name"] = df["ts_code"]
    out = df[["ts_code", "name"]].drop_duplicates("ts_code").reset_index(drop=True)
    UNIVERSE_META.write_text(json.dumps(
        {"index": "000300", "n": len(out),
         "stocks": out.to_dict(orient="records")},
        ensure_ascii=False, indent=2))
    return out


def load_constituents() -> pd.DataFrame:
    if UNIVERSE_META.exists():
        meta = json.loads(UNIVERSE_META.read_text())
        return pd.DataFrame(meta["stocks"])
    return fetch_csi300_constituents()


def _ohlcv_path(ts_code: str) -> Path:
    return OHLCV_DIR / f"{ts_code.replace('.', '_')}.parquet"


def _ak_symbol(ts_code: str) -> str:
    """600519.SH → sh600519。"""
    num, exch = ts_code.split(".")
    return f"{exch.lower()}{num}"


def fetch_stock_ohlcv(ts_code: str, start: str = PREDICT_START_DATE,
                      end: str | None = None, retries: int = 3) -> pd.DataFrame | None:
    """akshare 前复权日线 OHLCV。优先新浪（更稳），失败再试东财。"""
    import datetime as dt

    import akshare as ak

    end = end or dt.date.today().strftime("%Y%m%d")
    sina_sym = _ak_symbol(ts_code)
    em_sym = ts_code.split(".")[0]
    df = None
    last_err = None
    for attempt in range(1, retries + 1):
        try:
            df = ak.stock_zh_a_daily(symbol=sina_sym, start_date=start,
                                    end_date=end, adjust="qfq")
            if df is not None and not df.empty:
                break
        except Exception as exc:
            last_err = exc
        try:
            df = ak.stock_zh_a_hist(symbol=em_sym, period="daily",
                                    start_date=start, end_date=end, adjust="qfq")
            if df is not None and not df.empty:
                break
        except Exception as exc:
            last_err = exc
            logger.warning("拉取 %s 第 %d 次失败: %s", ts_code, attempt, last_err)
            if attempt < retries:
                time.sleep(1.2 * attempt)
            df = None
    if df is None or df.empty:
        if last_err:
            logger.warning("拉取 %s 最终失败: %s", ts_code, last_err)
        return None
    rename = {
        "日期": "date", "开盘": "open", "收盘": "close",
        "最高": "high", "最低": "low", "成交量": "volume",
        "成交额": "amount", "换手率": "turnover",
    }
    df = df.rename(columns={k: v for k, v in rename.items() if k in df.columns})
    keep = [c for c in ["date", "open", "high", "low", "close", "volume", "amount", "turnover"]
            if c in df.columns]
    df = df[keep].copy()
    df["date"] = pd.to_datetime(df["date"])
    df["ts_code"] = ts_code
    return df.sort_values("date").reset_index(drop=True)


def download_universe(max_stocks: int = PANEL_STOCK_LIMIT, sleep_s: float = 0.35,
                      start: str = PREDICT_START_DATE) -> dict:
    """断点续传下载成分股 OHLCV。返回统计信息。"""
    cons = load_constituents()
    stock_limit = min(max_stocks, PANEL_STOCK_LIMIT)
    cons = cons.head(stock_limit)
    ok = skip = fail = 0
    for i, row in cons.iterrows():
        code = row["ts_code"]
        path = _ohlcv_path(code)
        if path.exists():
            skip += 1
            continue
        df = fetch_stock_ohlcv(code, start=start)
        if df is not None and len(df) > 100:
            df.to_parquet(path, index=False)
            ok += 1
            logger.info("[%d/%d] %s %s 行", ok + skip + fail, len(cons), code, len(df))
        else:
            fail += 1
            logger.warning("跳过 %s（数据不足）", code)
        time.sleep(sleep_s)
    return {"total": len(cons), "downloaded": ok, "skipped": skip, "failed": fail}


def refresh_cached_universe(
    codes: list[str] | None = None,
    overlap_days: int = 120,
    max_workers: int = 4,
) -> dict:
    """增量更新已有股票的最近日线；失败时保留原缓存供预测降级使用。"""
    import datetime as dt

    selected = codes or list_available_codes()
    selected = selected[:PANEL_STOCK_LIMIT]
    if not selected:
        raise FileNotFoundError("没有可更新的本地股票池")
    start = (dt.date.today() - dt.timedelta(days=overlap_days)).strftime("%Y%m%d")
    end = dt.date.today().strftime("%Y%m%d")
    fetched: dict[str, pd.DataFrame | None] = {}
    with ThreadPoolExecutor(max_workers=max(1, min(max_workers, 8))) as executor:
        futures = {
            executor.submit(fetch_stock_ohlcv, code, start, end, 1): code
            for code in selected
        }
        for future in as_completed(futures):
            code = futures[future]
            try:
                fetched[code] = future.result()
            except Exception as exc:  # pragma: no cover - 网络库的非标准异常
                logger.warning("更新 %s 失败: %s", code, exc)
                fetched[code] = None

    updated = failed = 0
    latest_dates: list[pd.Timestamp] = []
    failed_codes: list[str] = []
    for code in selected:
        path = _ohlcv_path(code)
        incoming = fetched.get(code)
        if incoming is None or incoming.empty:
            failed += 1
            failed_codes.append(code)
            if path.exists():
                cached = pd.read_parquet(path, columns=["date"])
                if not cached.empty:
                    latest_dates.append(pd.to_datetime(cached["date"]).max())
            continue
        if path.exists():
            cached = pd.read_parquet(path)
            cached["date"] = pd.to_datetime(cached["date"])
            combined = pd.concat([cached, incoming], ignore_index=True)
        else:
            combined = incoming.copy()
        combined["date"] = pd.to_datetime(combined["date"])
        combined = (
            combined.sort_values("date")
            .drop_duplicates("date", keep="last")
            .reset_index(drop=True)
        )
        combined.to_parquet(path, index=False)
        latest_dates.append(combined["date"].max())
        updated += 1
    latest = max(latest_dates).strftime("%Y-%m-%d") if latest_dates else None
    return {
        "requested": len(selected),
        "updated": updated,
        "failed": failed,
        "failed_codes": failed_codes,
        "latest_market_date": latest,
        "source": "akshare",
        "fallback_to_cache": failed > 0,
    }


def _path_to_code(p: Path) -> str:
    # 600519_SH.parquet → 600519.SH
    stem = p.stem
    if stem.endswith("_SH"):
        return stem[:-3] + ".SH"
    if stem.endswith("_SZ"):
        return stem[:-3] + ".SZ"
    return stem.replace("_", ".")


def list_available_codes() -> list[str]:
    return sorted(_path_to_code(p) for p in OHLCV_DIR.glob("*.parquet"))


def load_panel(
    codes: list[str] | None = None,
    max_stocks: int = PANEL_STOCK_LIMIT,
) -> pd.DataFrame:
    """加载本地 OHLCV 长表。"""
    paths = sorted(OHLCV_DIR.glob("*.parquet"))
    if codes:
        wanted = {c.replace(".", "_") for c in codes}
        paths = [p for p in paths if p.stem in wanted]
    paths = paths[:min(max_stocks, PANEL_STOCK_LIMIT)]
    if not paths:
        raise FileNotFoundError(
            f"未找到行情 Parquet，请先运行: python scripts/panel/fetch_universe.py")
    frames = [pd.read_parquet(p) for p in paths]
    panel = pd.concat(frames, ignore_index=True)
    panel["date"] = pd.to_datetime(panel["date"])
    return panel.sort_values(["date", "ts_code"]).reset_index(drop=True)
