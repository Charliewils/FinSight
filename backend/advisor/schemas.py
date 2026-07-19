"""顾问模块 Pydantic 契约。"""
from __future__ import annotations

from pydantic import BaseModel, Field


class ClassifyRequest(BaseModel):
    answers: dict = Field(description="问卷答案")


class AdviceRequest(BaseModel):
    answers: dict
    persona: str | None = None


class ChatRequest(BaseModel):
    messages: list[dict]
    persona: str | None = None
    answers: dict | None = None


class ReviewGameRequest(BaseModel):
    game_id: str
