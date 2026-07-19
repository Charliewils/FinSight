"""用户画像落库（SQLite user_profiles）。待实现。"""
from __future__ import annotations


def save_profile(profile_id: str, data: dict) -> None:
    raise NotImplementedError("advisor.repository.save_profile 待实现")


def load_profile(profile_id: str) -> dict | None:
    raise NotImplementedError("advisor.repository.load_profile 待实现")
