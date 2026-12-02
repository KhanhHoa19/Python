"""Daily goal, listening streak and badges: pure functions over the per-day minutes (no database, no clock)."""

from __future__ import annotations

from typing import Any

ACTIVE_MINUTES = 1.0  # a day counts for the streak when at least this much was listened to

# (id, name, what it takes, metric, target)
BADGES = (
    ("first", "Khởi đầu", "Nghe được 1 phút đầu tiên", "minutes", 1),
    ("streak3", "Chuỗi 3 ngày", "Nghe 3 ngày liên tiếp", "best_streak", 3),
    ("streak7", "Chuỗi 7 ngày", "Nghe 7 ngày liên tiếp", "best_streak", 7),
    ("streak30", "Chuỗi 30 ngày", "Nghe 30 ngày liên tiếp", "best_streak", 30),
    ("hours10", "10 giờ nghe", "Tổng cộng 10 giờ nghe", "hours", 10),
    ("hours50", "50 giờ nghe", "Tổng cộng 50 giờ nghe", "hours", 50),
    ("books1", "Cuốn đầu tiên", "Nghe xong 1 cuốn sách", "books", 1),
    ("books5", "Mọt sách", "Nghe xong 5 cuốn sách", "books", 5),
)


def streaks(daily: list[dict[str, Any]]) -> tuple[int, int]:
    """(current streak, best streak) from the per-day rows, oldest first and today last.

    The current streak runs back from today; a quiet *today* does not break it yet (the day is not over), a quiet
    yesterday does."""
    active = [float(d["minutes"]) >= ACTIVE_MINUTES for d in daily]
    best = run = 0
    for day in active:
        run = run + 1 if day else 0
        best = max(best, run)
    current = 0
    for day in reversed(active[:-1] if active and not active[-1] else active):
        if not day:
            break
        current += 1
    return current, best


def badges(best_streak: int, total_minutes: float, books: int) -> list[dict[str, Any]]:
    """Every badge with whether it is earned and how far the reader is."""
    metrics = {"minutes": total_minutes, "best_streak": best_streak, "hours": total_minutes / 60.0, "books": books}
    return [
        {"id": badge_id, "name": name, "description": description, "earned": metrics[metric] >= target,
         "progress": round(min(metrics[metric], target), 1), "target": target}
        for badge_id, name, description, metric, target in BADGES
    ]
