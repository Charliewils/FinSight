"""模块二（game）HTTP 路由骨架。"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException

from backend.game.schemas import ActionRequest, NewGameRequest

router = APIRouter(prefix="/game", tags=["game"])


@router.post("/new")
def new_game(req: NewGameRequest):
    raise HTTPException(501, "游戏引擎尚未实现")


@router.get("/{game_id}/state")
def get_state(game_id: str):
    raise HTTPException(501, "游戏引擎尚未实现")


@router.post("/{game_id}/action")
def apply_action(game_id: str, req: ActionRequest):
    raise HTTPException(501, "游戏引擎尚未实现")


@router.post("/{game_id}/next_year")
def next_year(game_id: str):
    raise HTTPException(501, "游戏引擎尚未实现")


@router.get("/{game_id}/summary")
def summary(game_id: str):
    raise HTTPException(501, "游戏引擎尚未实现")
