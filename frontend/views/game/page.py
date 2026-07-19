"""模拟人生游戏页面骨架。"""
import streamlit as st

from frontend.ui import empty_state, metric_grid, page_header, section_title


def render() -> None:
    page_header(
        "模拟人生 · 理财游戏",
        "20 年回合制人生模拟 — 引擎与 UI 可并行推进。",
        eyebrow="Game · Life Sim",
        icon="gamepad-2",
        status="SKELETON",
    )
    metric_grid([
        {"label": "回合跨度", "value": "20 YR", "icon": "activity", "tone": "signal"},
        {"label": "API", "value": "/game/*", "delta": "501", "icon": "cpu", "tone": "ask"},
        {"label": "状态机", "value": "engine.py", "icon": "zap", "tone": ""},
        {"label": "终局出口", "value": "Advisor", "delta": "复盘桥接", "icon": "bot",
         "tone": "bid"},
    ])
    section_title("待实现", "ROADMAP")
    empty_state(
        "模块骨架已就位",
        "难度选择与开局 · 资产面板 / 本年事件 / 操作区 · 净资产曲线 · "
        "终局结算与「请 AI 顾问复盘」。后端接口当前返回 501。",
        icon="gamepad-2",
    )
