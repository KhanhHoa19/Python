"""Pydantic validation schemas for Book catalog and ingestion."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class CategoryResponse(BaseModel):
    id: int
    name: str
    slug: str
    icon: str
    color: str


class ProgressResponse(BaseModel):
    """One user's progress in a book (GET /api/books returns it with every book, so clients need no extra calls)."""

    status: Literal["unread", "reading", "completed"]
    is_favorite: bool
    current_chapter: int
    current_sentence_index: int
    completion_percentage: float
    last_read_at: str | None = None
    voice: str | None = None


class BookSummaryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    author: str
    total_chapters: int
    total_sentences: int
    total_words: int
    created_at: str | None = None
    is_public: bool = False  # a system book shared with everyone
    is_mine: bool = True  # False for a public book uploaded by someone else
    on_shelf: bool = True  # the book is on the caller's shelf (always true for their own books)
    category: CategoryResponse | None = None
    cover_url: str | None = None  # relative URL, e.g. /api/covers/<name>.jpg (readable without a token)
    progress: ProgressResponse | None = None  # None = the caller never opened it
    rating_average: float | None = None  # stars, None until somebody rates
    rating_count: int = 0


class BookDetailResponse(BookSummaryResponse):
    source_path: str
    content_hash: str
    description: str = ""  # written by whoever added the book
    estimated_minutes: int = 0  # at this reader's own listening speed
    following_book: bool = False  # the bell tells this reader about new chapters
    following_author: bool = False  # ... and about new books by the same author


MAX_TITLE_LENGTH = 255  # books.title is VARCHAR(255)
MAX_DESCRIPTION_LENGTH = 5000


def clean_description(value: str | None) -> str | None:
    """Trimmed text; line breaks stay (paragraphs), runs of blank lines collapse. Too long is an error, not a silent cut."""
    if value is None:
        return None
    lines = [" ".join(line.split()) for line in value.strip().splitlines()]
    text = "\n".join(lines)
    while "\n\n\n" in text:
        text = text.replace("\n\n\n", "\n\n")
    if len(text) > MAX_DESCRIPTION_LENGTH:
        raise ValueError(f"Description must be at most {MAX_DESCRIPTION_LENGTH} characters")
    return text


class BookRenameRequest(BaseModel):
    title: str = Field(max_length=MAX_TITLE_LENGTH * 4)  # real limit is checked after trimming

    @field_validator("title")
    @classmethod
    def _trimmed_title(cls, value: str) -> str:
        trimmed = " ".join(value.split())  # trim and collapse inner whitespace
        if not trimmed:
            raise ValueError("Title must not be empty")
        if len(trimmed) > MAX_TITLE_LENGTH:
            raise ValueError(f"Title must be at most {MAX_TITLE_LENGTH} characters")
        return trimmed


class BookUpdateRequest(BaseModel):
    """Change a book's title, author and/or category. Only the fields that are sent change (`category_id: null` clears it)."""

    title: str | None = Field(default=None, max_length=MAX_TITLE_LENGTH * 4)
    author: str | None = Field(default=None, max_length=MAX_TITLE_LENGTH * 2)
    category_id: int | None = None
    description: str | None = Field(default=None, max_length=MAX_DESCRIPTION_LENGTH * 2)  # "" clears it

    @field_validator("description")
    @classmethod
    def _clean_description(cls, value: str | None) -> str | None:
        return clean_description(value)

    @field_validator("author")
    @classmethod
    def _trimmed_author(cls, value: str | None) -> str | None:
        if value is None:
            return None
        trimmed = " ".join(value.split())
        if len(trimmed) > MAX_TITLE_LENGTH:
            raise ValueError(f"Author must be at most {MAX_TITLE_LENGTH} characters")
        return trimmed

    @field_validator("title")
    @classmethod
    def _trimmed_title(cls, value: str | None) -> str | None:
        if value is None:
            return None
        trimmed = " ".join(value.split())
        if not trimmed:
            raise ValueError("Title must not be empty")
        if len(trimmed) > MAX_TITLE_LENGTH:
            raise ValueError(f"Title must be at most {MAX_TITLE_LENGTH} characters")
        return trimmed


class FavoriteRequest(BaseModel):
    is_favorite: bool


class SearchHit(BaseModel):
    sentence_index: int
    chapter_index: int
    chapter_title: str
    text: str


class SearchResponse(BaseModel):
    query: str
    hits: list[SearchHit]
    has_more: bool  # more sentences match than were returned


class FollowRequest(BaseModel):
    kind: Literal["book", "author"]
    following: bool


class ChapterAddedResponse(BaseModel):
    chapter_index: int
    title: str
    total_chapters: int


class StatusRequest(BaseModel):
    status: Literal["completed", "unread"]  # "Đánh dấu đã nghe xong" / "Nghe lại từ đầu"


class ShelfCountsResponse(BaseModel):
    unread: int
    reading: int
    completed: int
    favorite: int


class BookSentenceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    sentence_index: int
    chapter_index: int
    text_content: str
    word_count: int


class BookSentencesListResponse(BaseModel):
    book_id: int
    total_sentences: int
    sentences: list[BookSentenceResponse]


class BookUploadSuccessResponse(BaseModel):
    status: str = "success"
    book_id: int
    title: str
    total_chapters: int
    total_sentences: int
    total_words: int


class ChapterResponse(BaseModel):
    chapter_index: int
    title: str
    start_sentence_index: int
    end_sentence_index: int
    sentence_count: int
    word_count: int


class BookChaptersResponse(BaseModel):
    book_id: int
    chapters: list[ChapterResponse]
