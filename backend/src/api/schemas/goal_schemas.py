"""Daily goal, streak and badges."""

from __future__ import annotations

from pydantic import BaseModel, Field


class BadgeResponse(BaseModel):
    id: str
    name: str
    description: str
    earned: bool
    progress: float
    target: float


class GoalsResponse(BaseModel):
    goal_minutes: int  # 0 = no goal
    today_minutes: float
    goal_reached: bool
    streak: int
    best_streak: int
    total_hours: float
    completed_books: int
    badges: list[BadgeResponse]


class GoalRequest(BaseModel):
    goal_minutes: int = Field(ge=0, le=600)
