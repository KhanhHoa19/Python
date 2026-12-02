"""The notification bell: list what is new for the signed-in reader and mark it as read."""

from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, Response

from src.api.deps import current_user
from src.api.schemas.notification_schemas import (
    MarkReadRequest,
    NotificationResponse,
    NotificationsResponse,
)
from src.core.auth.users import User
from src.core.notifications import celebrate_goal
from src.core.storage.db import get_db_engine
from src.core.storage.repositories import SqlNotificationRepository

router = APIRouter(tags=["notifications"])

MAX_LIMIT = 100


@router.get("", response_model=NotificationsResponse)
def list_notifications(limit: int = 30, user: User = Depends(current_user)) -> NotificationsResponse:
    repo = SqlNotificationRepository(get_db_engine(), user.id)
    celebrate_goal(get_db_engine(), user.id)  # likewise: made when the bell is read
    repo.remind_stale()  # reminders are made when the bell is read, so no background job is needed
    unread, rows = repo.recent(min(max(limit, 1), MAX_LIMIT))
    return NotificationsResponse(unread=unread, items=[
        NotificationResponse(**{**r, "created_at": r["created_at"].isoformat() if isinstance(r["created_at"], datetime)
                                else r["created_at"]})
        for r in rows
    ])


@router.post("/read", status_code=204)
def mark_read(req: MarkReadRequest, user: User = Depends(current_user)) -> Response:
    SqlNotificationRepository(get_db_engine(), user.id).mark_read(req.ids)
    return Response(status_code=204)
