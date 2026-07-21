"""模块二（game）HTTP 路由。

首版可玩内容为静态「行情侦探社」（见 /static/market_detective/）。
下列 /game/* 人生模拟契约保留作 backlog，当前仍返回 501。
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException

from backend.game.schemas import ActionRequest, NewGameRequest

router = APIRouter(prefix="/game", tags=["game"])


@router.post("/new")
def new_game(req: NewGameRequest):
    raise HTTPException(501, "人生模拟引擎尚未实现；请玩 /static/market_detective/")


@router.get("/{game_id}/state")
def get_state(game_id: str):
    raise HTTPException(501, "人生模拟引擎尚未实现；请玩 /static/market_detective/")


@router.post("/{game_id}/action")
def apply_action(game_id: str, req: ActionRequest):
    raise HTTPException(501, "人生模拟引擎尚未实现；请玩 /static/market_detective/")


@router.post("/{game_id}/next_year")
def next_year(game_id: str):
    raise HTTPException(501, "人生模拟引擎尚未实现；请玩 /static/market_detective/")


@router.get("/{game_id}/summary")
def summary(game_id: str):
    raise HTTPException(501, "人生模拟引擎尚未实现；请玩 /static/market_detective/")
