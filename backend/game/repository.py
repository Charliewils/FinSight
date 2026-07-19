"""游戏存档读写（SQLite game_saves 表）。待实现。"""
from __future__ import annotations


def save_game(game_id: str, state: dict) -> None:
    raise NotImplementedError("game.repository.save_game 待实现")


def load_game(game_id: str) -> dict | None:
    raise NotImplementedError("game.repository.load_game 待实现")
