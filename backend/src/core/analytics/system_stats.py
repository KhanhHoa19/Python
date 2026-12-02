"""System-wide statistics for the administrator (Pandas). Pure functions over rows the repository read: no database, no clock.

A session row is (user_id, book_id, start_time, duration_seconds, words_read, title, author, category_name);
only members' sessions are passed in, so an administrator's own previews never count."""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from datetime import date
from typing import Any

import pandas as pd

COLUMNS = ["user", "book", "start", "seconds", "words", "title", "author", "category"]
TOP_BOOKS = 5


def _frame(rows: Iterable[Sequence[Any]]) -> pd.DataFrame:
    frame = pd.DataFrame(list(rows), columns=COLUMNS)
    for name in ("seconds", "words"):  # MySQL hands back Decimal for sums
        frame[name] = pd.to_numeric(frame[name], errors="coerce").fillna(0.0).astype(float)
    frame["category"] = frame["category"].fillna("Chưa phân loại")
    if not frame.empty:
        frame["day"] = pd.to_datetime(frame["start"], utc=True, format="mixed").dt.tz_localize(None).dt.normalize()
    return frame


def daily(rows: Iterable[Sequence[Any]], chars_by_day: Mapping[str, int], days: int, today: date) -> list[dict[str, Any]]:
    """One row per day of the last `days` days: distinct listeners, sessions, minutes and characters sent to the TTS."""
    days = max(1, days)
    index = pd.date_range(end=pd.Timestamp(today), periods=days, freq="D")
    frame = _frame(rows)
    if frame.empty:
        per_day = pd.DataFrame(0.0, index=index, columns=["listeners", "sessions", "seconds"])
    else:
        per_day = (
            frame.groupby("day")
            .agg(listeners=("user", "nunique"), sessions=("user", "size"), seconds=("seconds", "sum"))
            .reindex(index, fill_value=0)
        )
    return [
        {"date": day.date().isoformat(), "listeners": int(r.listeners), "sessions": int(r.sessions),
         "minutes": round(float(r.seconds) / 60.0, 1), "chars": int(chars_by_day.get(day.date().isoformat(), 0))}
        for day, r in per_day.iterrows()
    ]


def top_books(rows: Iterable[Sequence[Any]], limit: int = TOP_BOOKS) -> list[dict[str, Any]]:
    """The books listened to for the longest time, with how many different members listened."""
    frame = _frame(rows)
    if frame.empty:
        return []
    per_book = (
        frame.groupby(["book", "title", "author", "category"])
        .agg(seconds=("seconds", "sum"), listeners=("user", "nunique"), sessions=("user", "size"))
        .reset_index()
        .sort_values(["seconds", "book"], ascending=[False, True])
        .head(limit)
    )
    return [
        {"book_id": int(r.book), "title": str(r.title), "author": str(r.author or ""), "category": str(r.category),
         "minutes": round(float(r.seconds) / 60.0, 1), "listeners": int(r.listeners), "sessions": int(r.sessions)}
        for r in per_book.itertuples()
    ]


def by_category(rows: Iterable[Sequence[Any]]) -> list[dict[str, Any]]:
    """Listening time per category, longest first."""
    frame = _frame(rows)
    if frame.empty:
        return []
    per_category = (
        frame.groupby("category").agg(seconds=("seconds", "sum"), sessions=("user", "size"))
        .sort_values("seconds", ascending=False)
    )
    return [
        {"category": str(name), "minutes": round(float(r.seconds) / 60.0, 1), "sessions": int(r.sessions)}
        for name, r in per_category.iterrows()
    ]


def totals(rows: Iterable[Sequence[Any]]) -> dict[str, Any]:
    """Listeners, sessions, hours and words over the whole period."""
    frame = _frame(rows)
    if frame.empty:
        return {"listeners": 0, "sessions": 0, "hours": 0.0, "words": 0}
    return {"listeners": int(frame["user"].nunique()), "sessions": int(len(frame)),
            "hours": round(float(frame["seconds"].sum()) / 3600.0, 1), "words": int(frame["words"].sum())}
