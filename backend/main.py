"""FastAPI 后端入口：组装三大模块 router + 共享生命周期。"""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from logging.handlers import TimedRotatingFileHandler

from apscheduler.schedulers.background import BackgroundScheduler
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from backend import db
from backend.config import PROJECT_ROOT
from backend.game.router import router as game_router
from backend.panel.risk.report import build_risk_report
from backend.panel.router import router as panel_router
from backend.panel.predict.jobs import daily_alpha_job

_DETECTIVE_STATIC = PROJECT_ROOT / "frontend" / "static" / "market_detective"
_DESK_PET_STATIC = PROJECT_ROOT / "frontend" / "static" / "desk_pet"


def _setup_logging() -> None:
    log_dir = PROJECT_ROOT / "logs"
    log_dir.mkdir(exist_ok=True)
    handler = TimedRotatingFileHandler(log_dir / "app.log", when="midnight",
                                       backupCount=30, encoding="utf-8")
    handler.setFormatter(logging.Formatter(
        "%(asctime)s %(levelname)s %(name)s: %(message)s"))
    logging.basicConfig(level=logging.INFO,
                        handlers=[handler, logging.StreamHandler()])


_setup_logging()
logger = logging.getLogger(__name__)


def _daily_risk_job() -> None:
    """日终任务：拉数据 → 算风险报告 → 指标与告警落库。"""
    logger.info("日终风险计算任务开始")
    try:
        report = build_risk_report(persist=True)
        logger.info("日终风险计算完成: as_of=%s 告警=%d",
                    report["as_of"], len(report["alerts"]))
    except Exception:
        logger.exception("日终风险计算失败")


@asynccontextmanager
async def lifespan(app: FastAPI):
    db.init_db()
    scheduler = BackgroundScheduler(timezone="Asia/Shanghai")
    scheduler.add_job(_daily_risk_job, "cron", day_of_week="mon-fri",
                      hour=15, minute=30, id="daily_risk")
    # 收盘后稍晚：增量行情 + Alpha 推理落库
    scheduler.add_job(daily_alpha_job, "cron", day_of_week="mon-fri",
                      hour=16, minute=0, id="daily_alpha")
    scheduler.start()
    logger.info("APScheduler 已启动（风险 15:30 / Alpha 16:00）")
    yield
    scheduler.shutdown(wait=False)


app = FastAPI(title="FinSight API", version="0.3.0", lifespan=lifespan)
app.include_router(panel_router)
app.include_router(game_router)

if _DETECTIVE_STATIC.is_dir():
    app.mount(
        "/static/market_detective",
        StaticFiles(directory=str(_DETECTIVE_STATIC), html=True),
        name="market_detective",
    )

if _DESK_PET_STATIC.is_dir():
    app.mount(
        "/static/desk_pet",
        StaticFiles(directory=str(_DESK_PET_STATIC)),
        name="desk_pet",
    )
