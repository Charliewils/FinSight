"""LLM 连接配置：支持 DeepSeek chat / reasoner 档位。"""
from __future__ import annotations

import os
from typing import Any

# 档位 → 实际模型名（DeepSeek）
_DEEPSEEK_PROFILES = {
    "chat": "deepseek-chat",
    "reasoner": "deepseek-reasoner",
}

# 通用别名（非 DeepSeek 时也可把 profile 当提示）
_GENERIC_PROFILES = {
    "chat": "gpt-4o-mini",
    "reasoner": "o4-mini",
}


def llm_enabled() -> bool:
    return bool(os.environ.get("FINSIGHT_LLM_API_KEY") or os.environ.get("OPENAI_API_KEY"))


def llm_api_key() -> str:
    return (
        os.environ.get("FINSIGHT_LLM_API_KEY")
        or os.environ.get("OPENAI_API_KEY")
        or ""
    )


def llm_base_url() -> str:
    return (
        os.environ.get("FINSIGHT_LLM_BASE_URL")
        or os.environ.get("OPENAI_BASE_URL")
        or "https://api.openai.com/v1"
    ).rstrip("/")


def is_deepseek(base_url: str | None = None) -> bool:
    base = (base_url or llm_base_url()).lower()
    return "deepseek" in base


def normalize_profile(profile: str | None) -> str:
    """统一为 chat | reasoner。"""
    raw = (profile or os.environ.get("FINSIGHT_LLM_PROFILE") or "chat").strip().lower()
    if raw in {"reasoner", "think", "reasoning", "r1"}:
        return "reasoner"
    if raw in {"chat", "fast", "normal", "default"}:
        return "chat"
    # 允许直接写模型名时当作显式模型，profile 仍记 chat
    return "chat"


def resolve_llm_model(profile: str | None = None) -> tuple[str, str]:
    """返回 (profile, model_name)。

    优先级：
    1. 请求/参数传入的 profile（chat|reasoner）
    2. FINSIGHT_LLM_MODEL / OPENAI_MODEL 显式模型名
    3. FINSIGHT_LLM_PROFILE + 供应商默认映射
    """
    # 显式模型名（若未传 profile 覆盖意图）
    explicit = (
        os.environ.get("FINSIGHT_LLM_MODEL")
        or os.environ.get("OPENAI_MODEL")
        or ""
    ).strip()

    prof = normalize_profile(profile)

    # 若调用方明确传了 profile，按档位映射（即使 env 里写了 MODEL）
    if profile is not None and str(profile).strip():
        if is_deepseek():
            return prof, _DEEPSEEK_PROFILES[prof]
        if explicit:
            return prof, explicit
        return prof, _GENERIC_PROFILES[prof]

    # 未传 profile：优先用 env 里的具体模型名
    if explicit:
        # 根据模型名反推档位，方便前端展示
        if "reasoner" in explicit.lower() or explicit.lower().startswith("o1") or explicit.lower().startswith("o3") or explicit.lower().startswith("o4"):
            return "reasoner", explicit
        return "chat", explicit

    if is_deepseek():
        return prof, _DEEPSEEK_PROFILES[prof]
    return prof, _GENERIC_PROFILES[prof]


def build_chat_payload(
    *,
    model: str,
    messages: list[dict[str, str]],
    profile: str = "chat",
) -> dict[str, Any]:
    """按模型档位构造请求体。reasoner 不传 temperature。"""
    body: dict[str, Any] = {
        "model": model,
        "messages": messages,
    }
    if profile != "reasoner":
        body["temperature"] = 0.35
    return body


def llm_timeout_seconds(profile: str = "chat") -> int:
    """reasoner 更慢，给更长超时。"""
    if profile == "reasoner":
        return int(os.environ.get("FINSIGHT_LLM_TIMEOUT_REASONER", "180"))
    return int(os.environ.get("FINSIGHT_LLM_TIMEOUT", "60"))
