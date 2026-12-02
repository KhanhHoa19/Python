"""Star ratings and comments."""

from __future__ import annotations

from pydantic import BaseModel, Field, field_validator


class ReviewRequest(BaseModel):
    rating: int = Field(ge=1, le=5)
    comment: str = Field(default="", max_length=1000)

    @field_validator("comment")
    @classmethod
    def _tidy(cls, value: str) -> str:
        return "\n".join(" ".join(line.split()) for line in value.strip().splitlines())


class ReviewResponse(BaseModel):
    user_id: int
    user_name: str
    rating: int
    comment: str
    updated_at: str | None = None
    is_mine: bool


class ReviewsResponse(BaseModel):
    average: float | None  # None until somebody rates
    count: int
    mine: ReviewResponse | None
    items: list[ReviewResponse]
