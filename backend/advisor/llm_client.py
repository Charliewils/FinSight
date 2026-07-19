"""LLM 客户端（DeepSeek/OpenAI），失败时降级为模板回答。待实现。"""
from __future__ import annotations


def chat(messages: list[dict], system: str | None = None) -> str:
    raise NotImplementedError("advisor.llm_client.chat 待实现")
