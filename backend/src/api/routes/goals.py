"""The reader's daily listening goal, streak and badges."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from src.api.deps import current_user
from src.api.schemas.goal_schemas import BadgeResponse, GoalRequest, GoalsResponse
from src.core.analytics.goals import badges, streaks
from src.core.auth.users import User
from src.core.storage.db import get_db_engine
from src.core.storage.repositories import SqlGoalRepository

router = APIRouter(tags=["goals"])

HISTORY_DAYS = 365  # how far back the streak is looked for


def build_goals(repo: SqlGoalRepository) -> GoalsResponse:
    daily = repo.daily_minutes(HISTORY_DAYS)
    current, best = streaks(daily)
    hours, books = repo.totals()
    goal = repo.goal_minutes()
    today = float(daily[-1]["minutes"]) if daily else 0.0
    return GoalsResponse(
        goal_minutes=goal, today_minutes=today, goal_reached=goal > 0 and today >= goal, streak=current, best_streak=best,
        total_hours=round(hours, 1), completed_books=books, badges=[BadgeResponse(**b) for b in badges(best, hours * 60.0, books)],
    )


@router.get("", response_model=GoalsResponse)
def get_goals(user: User = Depends(current_user)) -> GoalsResponse:
    return build_goals(SqlGoalRepository(get_db_engine(), user.id))


@router.put("", response_model=GoalsResponse)
def set_goal(req: GoalRequest, user: User = Depends(current_user)) -> GoalsResponse:
    """The minutes to listen to each day (0 switches the goal off)."""
    repo = SqlGoalRepository(get_db_engine(), user.id)
    repo.set_goal_minutes(req.goal_minutes)
    return build_goals(repo)


