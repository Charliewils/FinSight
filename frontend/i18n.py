"""Small runtime i18n helpers for the Streamlit frontend."""
from __future__ import annotations

import streamlit as st


LANGUAGE_LABELS = {
    "zh": "中文",
    "en": "English",
}


def language() -> str:
    """Return the active UI language, defaulting to Simplified Chinese."""
    value = st.session_state.get("_fs_language", "zh")
    return value if value in LANGUAGE_LABELS else "zh"


def is_english() -> bool:
    return language() == "en"


def tr(zh: str, en: str) -> str:
    """Choose a translated UI string at render time."""
    return en if is_english() else zh

