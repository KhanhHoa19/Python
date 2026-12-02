"""Star ratings and comments on books (mounted under /api/books)."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Response

from src.api.deps import current_user, require_admin, visible_book
from src.api.schemas.review_schemas import ReviewRequest, ReviewResponse, ReviewsResponse
from src.core.audit import audit
from src.core.auth.users import User
from src.core.storage.db import get_db_engine
from src.core.storage.repositories import SqlReviewRepository

router = APIRouter(tags=["reviews"])

LIST_LIMIT = 50


def _when(value: Any) -> str | None:
    return value.isoformat() if isinstance(value, datetime) else (str(value) if value else None)


@router.get("/{book_id}/reviews", response_model=ReviewsResponse)
def list_reviews(book_id: int, user: User = Depends(current_user)) -> ReviewsResponse:
    engine = get_db_engine()
    visible_book(engine, book_id, user)
    repo = SqlReviewRepository(engine)
    items = [ReviewResponse(**{**r, "updated_at": _when(r["updated_at"]), "is_mine": r["user_id"] == user.id}) for r in repo.for_book(book_id, LIST_LIMIT)]
    average, count = repo.summaries([book_id]).get(book_id, (None, 0))
    mine = next((i for i in items if i.is_mine), None)
    return ReviewsResponse(average=average, count=count, mine=mine, items=items)


@router.put("/{book_id}/review", status_code=204)
def save_review(book_id: int, req: ReviewRequest, user: User = Depends(current_user)) -> Response:
    """Rate a book 1-5 stars with an optional comment; saving again replaces the reader's earlier review."""
    if user.is_admin:
        raise HTTPException(403, "Administrators do not rate books.")
    engine = get_db_engine()
    visible_book(engine, book_id, user)
    SqlReviewRepository(engine).upsert(user.id, book_id, req.rating, req.comment)
    return Response(status_code=204)


@router.delete("/{book_id}/review", status_code=204)
def delete_my_review(book_id: int, user: User = Depends(current_user)) -> Response:
    engine = get_db_engine()
    visible_book(engine, book_id, user)
    SqlReviewRepository(engine).delete(user.id, book_id)
    return Response(status_code=204)


@router.delete("/{book_id}/reviews/{reviewer_id}", status_code=204)
def remove_review(book_id: int, reviewer_id: int, admin: User = Depends(require_admin)) -> Response:
    """Moderation: an administrator removes somebody's review (it is written to the audit log)."""
    engine = get_db_engine()
    book = visible_book(engine, book_id, admin)
    if not SqlReviewRepository(engine).delete(reviewer_id, book_id):
        raise HTTPException(404, "Review not found")
    audit(engine, admin, "Xóa nhận xét", f"{book.title} (người dùng #{reviewer_id})")
    return Response(status_code=204)
