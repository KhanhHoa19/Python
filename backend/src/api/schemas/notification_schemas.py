"""The notification bell."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel


class NotificationResponse(BaseModel):
    id: int
    kind: Literal["new_book", "new_chapter", "book_update", "resume", "system", "goal"]
    title: str
    body: str
    book_id: int | None
    is_read: bool
    created_at: str | None


class NotificationsResponse(BaseModel):
    unread: int  # the red number on the bell
    items: list[NotificationResponse]  # newest first


class MarkReadRequest(BaseModel):
    ids: list[int] | None = None  # None: all of them
