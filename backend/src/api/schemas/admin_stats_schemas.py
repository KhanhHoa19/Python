"""Administrator statistics."""

from __future__ import annotations

from pydantic import BaseModel


class SystemDaily(BaseModel):
    date: str
    listeners: int
    sessions: int
    minutes: float
    chars: int


class SystemTopBook(BaseModel):
    book_id: int
    title: str
    author: str
    category: str
    minutes: float
    listeners: int
    sessions: int


class SystemCategory(BaseModel):
    category: str
    minutes: float
    sessions: int


class SystemTotals(BaseModel):
    members: int
    admins: int
    public_books: int
    listeners: int  # members who listened in the period
    sessions: int
    hours: float
    words: int


class SystemTts(BaseModel):
    total_calls: int
    avg_latency_ms: float
    p95_latency_ms: float
    max_latency_ms: float
    success_rate: float
    chars_today: int
    daily_char_limit: int  # 0 = unlimited


class SystemStatsResponse(BaseModel):
    days: int
    totals: SystemTotals
    daily: list[SystemDaily]
    top_books: list[SystemTopBook]
    categories: list[SystemCategory]
    tts: SystemTts
