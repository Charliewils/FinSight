"""模块三（advisor）HTTP 路由骨架。"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException

from backend.advisor.schemas import (
    AdviceRequest,
    ChatRequest,
    ClassifyRequest,
    ReviewGameRequest,
)

router = APIRouter(prefix="/advisor", tags=["advisor"])


@router.post("/classify")
def classify(req: ClassifyRequest):
    raise HTTPException(501, "顾问分类器尚未实现")


@router.post("/advice")
def advice(req: AdviceRequest):
    raise HTTPException(501, "顾问规则引擎尚未实现")


@router.post("/chat")
def chat(req: ChatRequest):
    raise HTTPException(501, "顾问对话尚未实现")


@router.post("/review_game")
def review_game(req: ReviewGameRequest):
    raise HTTPException(501, "游戏复盘尚未实现")
