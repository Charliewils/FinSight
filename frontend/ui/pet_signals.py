"""桌宠通知信号：让任意页面都能让智能投资助手「惊讶」一下（收到提醒/告警）。

用法：在任意页面渲染逻辑中调用一次 notify_pet(...)，桌宠在下次绘制时
会短暂切到指定表情并弹出提示气泡，几秒后自动恢复原状态。
"""
from __future__ import annotations

import streamlit as st

_QUEUE_KEY = "_fs_pet_notify_queue"


def notify_pet(message: str, mood: str = "surprised", *, ms: int = 3600) -> None:
    """排队一条一次性桌宠提醒（下次渲染桌宠时消费）。"""
    queue = st.session_state.get(_QUEUE_KEY) or []
    queue.append({"message": message, "mood": mood, "ms": ms})
    st.session_state[_QUEUE_KEY] = queue


def pop_pending_notification() -> dict | None:
    queue = st.session_state.get(_QUEUE_KEY) or []
    if not queue:
        return None
    item = queue.pop(0)
    st.session_state[_QUEUE_KEY] = queue
    return item
