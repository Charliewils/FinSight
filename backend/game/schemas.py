"""游戏模块 Pydantic 契约（冻结后供前后端并行开发）。"""
from __future__ import annotations

from pydantic import BaseModel, Field


class NewGameRequest(BaseModel):
    difficulty: str = Field(default="normal",
                            description="easy | normal | hard")


class GameAction(BaseModel):
    kind: str = Field(description="buy_stock | sell_stock | buy_house | ...")
    payload: dict = Field(default_factory=dict)


class ActionRequest(BaseModel):
    actions: list[GameAction]


class GameIdResponse(BaseModel):
    game_id: str
    state: dict
