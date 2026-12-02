"""System-wide statistics (Pandas): fixed rows in, numbers out."""

from __future__ import annotations

from datetime import date

from src.core.analytics import system_stats

# (user, book, start, seconds, words, title, author, category)
ROWS = [
    (1, 10, "2026-11-30 08:00:00", 600, 1500, "Sách A", "Nam Cao", "Truyện ngắn"),
    (2, 10, "2026-11-30 21:00:00", 1200, 3000, "Sách A", "Nam Cao", "Truyện ngắn"),
    (1, 11, "2026-12-01 09:30:00", 300, 700, "Sách B", None, None),
]


def test_daily_counts_distinct_listeners_and_zero_fills_the_quiet_days() -> None:
    result = system_stats.daily(ROWS, {"2026-12-01": 4200}, days=3, today=date(2026, 12, 1))
    assert [d["date"] for d in result] == ["2026-11-29", "2026-11-30", "2026-12-01"]
    assert result[0] == {"date": "2026-11-29", "listeners": 0, "sessions": 0, "minutes": 0.0, "chars": 0}
    assert (result[1]["listeners"], result[1]["sessions"], result[1]["minutes"]) == (2, 2, 30.0)  # two people on the same day
    assert (result[2]["listeners"], result[2]["chars"]) == (1, 4200)


def test_top_books_order_by_listening_time_and_categories_fall_back() -> None:
    top = system_stats.top_books(ROWS, limit=1)
    assert [(b["title"], b["minutes"], b["listeners"], b["sessions"]) for b in top] == [("Sách A", 30.0, 2, 2)]
    assert [c["category"] for c in system_stats.by_category(ROWS)] == ["Truyện ngắn", "Chưa phân loại"]


def test_totals_and_the_empty_case() -> None:
    assert system_stats.totals(ROWS) == {"listeners": 2, "sessions": 3, "hours": 0.6, "words": 5200}
    assert system_stats.totals([]) == {"listeners": 0, "sessions": 0, "hours": 0.0, "words": 0}
    assert system_stats.top_books([]) == [] and system_stats.by_category([]) == []
    assert len(system_stats.daily([], {}, days=5, today=date(2026, 12, 1))) == 5
