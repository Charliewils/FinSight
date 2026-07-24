"""与 /ai/chat/stream 对接：逐事件消费，驱动桌宠表情与打字机效果。"""
from __future__ import annotations

import json
from typing import Iterator

import requests

from frontend.api_client import API_BASE


def stream_chat_events(
    question: str,
    history: list[dict] | None = None,
    page_context: dict | None = None,
    llm_profile: str | None = None,
) -> Iterator[dict]:
    """POST /ai/chat/stream，按行解析 SSE，逐个 yield 事件 dict。

    事件类型：thinking / tool_start / tool_done / token / done / error。
    调用方失败时应自行捕获异常并回退。
    """
    resp = requests.post(
        f"{API_BASE}/ai/chat/stream",
        json={
            "question": question,
            "history": history or [],
            "page_context": page_context,
            "llm_profile": llm_profile,
        },
        stream=True,
        timeout=300,
    )
    resp.raise_for_status()
    for raw_line in resp.iter_lines(decode_unicode=True):
        if not raw_line or not raw_line.startswith("data:"):
            continue
        payload = raw_line[len("data:"):].strip()
        if not payload:
            continue
        try:
            yield json.loads(payload)
        except json.JSONDecodeError:
            continue
