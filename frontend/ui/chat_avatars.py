"""Chat message avatars for 智能投资助手 — soft circular badges."""
from __future__ import annotations

from pathlib import Path

_AVATAR_DIR = Path(__file__).resolve().parent.parent / "static" / "avatars"
_USER = _AVATAR_DIR / "user_v2.svg"
_ADVISOR = _AVATAR_DIR / "advisor_v2.svg"


def chat_avatar(role: str) -> str:
    """Return a local SVG path for Streamlit ``st.chat_message`` avatar."""
    if role == "assistant":
        return str(_ADVISOR)
    return str(_USER)
