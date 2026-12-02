"""Collections of books."""

from __future__ import annotations

from pydantic import BaseModel, Field, field_validator


class CollectionRequest(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    description: str = Field(default="", max_length=400)
    is_public: bool = False  # administrators' collections are always public; a member cannot publish one

    @field_validator("name", "description")
    @classmethod
    def _tidy(cls, value: str) -> str:
        return " ".join(value.split())


class CollectionUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=400)

    @field_validator("name", "description")
    @classmethod
    def _tidy(cls, value: str | None) -> str | None:
        return None if value is None else " ".join(value.split())


class CollectionResponse(BaseModel):
    id: int
    name: str
    description: str
    is_public: bool
    is_mine: bool
    owner_name: str | None = None
    book_count: int
    has_book: bool = False  # only meaningful when the list was asked for one book
    covers: list[str] = []  # up to four cover URLs, for a collage


class CollectionBookResponse(BaseModel):
    id: int
    title: str
    author: str
    cover_url: str | None = None
    category: str | None = None
    total_chapters: int
    total_words: int


class CollectionDetailResponse(CollectionResponse):
    books: list[CollectionBookResponse]
