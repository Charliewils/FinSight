"""游戏纯状态机（不依赖 FastAPI / Streamlit）。待实现。"""
from __future__ import annotations


class GameEngine:
    """输入：当前状态 + 本回合决策 → 输出：新状态 + 年度结算报告。"""

    def __init__(self, difficulty: str = "normal"):
        self.difficulty = difficulty

    def new_game(self) -> dict:
        raise NotImplementedError("GameEngine.new_game 待实现")

    def apply_actions(self, state: dict, actions: list[dict]) -> dict:
        raise NotImplementedError("GameEngine.apply_actions 待实现")

    def next_year(self, state: dict) -> tuple[dict, dict]:
        raise NotImplementedError("GameEngine.next_year 待实现")

    def summarize(self, state: dict) -> dict:
        raise NotImplementedError("GameEngine.summarize 待实现")
