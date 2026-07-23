"""模拟人生游戏页面骨架。"""
import streamlit as st

from frontend.i18n import tr
from frontend.ui import empty_state, metric_grid, page_header, section_title


def render() -> None:
    page_header(
        tr("模拟人生 · 理财游戏", "Life Simulator · Finance Game"),
        tr("20 年回合制人生模拟 — 引擎与 UI 可并行推进。",
           "A 20-year turn-based life simulation with independent engine and UI development."),
        eyebrow="Game · Life Sim",
        icon="gamepad-2",
        status=tr("框架阶段", "SKELETON"),
    )
    metric_grid([
        {"label": tr("回合跨度", "Time Span"), "value": "20 YR", "icon": "activity", "tone": "signal"},
        {"label": "API", "value": "/game/*", "delta": "501", "icon": "cpu", "tone": "ask"},
        {"label": tr("状态机", "State Machine"), "value": "engine.py", "icon": "zap", "tone": ""},
        {"label": tr("终局出口", "Endgame Handoff"), "value": "Advisor",
         "delta": tr("复盘桥接", "Review bridge"), "icon": "bot",
         "tone": "bid"},
    ])
    section_title(tr("待实现", "Roadmap"), "ROADMAP")
    empty_state(
        tr("模块骨架已就位", "Module skeleton is ready"),
        tr(
            "难度选择与开局 · 资产面板 / 本年事件 / 操作区 · 净资产曲线 · "
            "终局结算与「请 AI 顾问复盘」。后端接口当前返回 501。",
            "Planned: difficulty and game setup, asset dashboard, annual events, actions, "
            "net-worth curve, endgame settlement, and an AI Advisor review. The backend currently returns 501.",
        ),
        icon="gamepad-2",
    )
