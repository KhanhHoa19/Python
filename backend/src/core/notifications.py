"""Who hears about what: turns an event (a new book, an edit, an announcement) into rows on readers' bells."""

from __future__ import annotations

from sqlalchemy import Engine, text

from src.core.models.book import Book
from src.core.storage.repositories import (
    SqlCategoryRepository,
    SqlFollowRepository,
    SqlGoalRepository,
    SqlNotificationRepository,
    author_key,
)

FAVORITES_KEY = "favorite_categories"  # user_settings key written by the recommendation screen


def known_author(author: str | None) -> bool:
    return bool(author and author.strip() and author != "Unknown")


def _without(user_ids: list[int], actor_id: int | None) -> list[int]:
    """Everybody but the person who made the change: they know."""
    return [u for u in dict.fromkeys(user_ids) if u != actor_id]


def _fans_of_category(engine: Engine, category_slug: str) -> list[int]:
    # shortcut: reads every reader's favourites and filters here; fine for a classroom-sized user base, index it beyond that.
    with engine.connect() as conn:
        rows = conn.execute(text("SELECT user_id, setting_value FROM user_settings WHERE setting_key = :k"), {"k": FAVORITES_KEY}).fetchall()
    return [int(user_id) for user_id, value in rows if category_slug in (value or "").split(",")]


def announce_new_book(engine: Engine, book: Book, actor_id: int | None) -> int:
    """A public book appeared: tell followers of its author, then readers whose favourite categories include its category
    (nobody twice). Returns how many bells rang."""
    sent = 0
    told: list[int] = []
    if known_author(book.author):
        told = _without(SqlFollowRepository.followers(engine, "author", author_key(book.author)), actor_id)
        sent += SqlNotificationRepository.publish(engine, told, "new_book", f"Sách mới của {book.author}", book.title, book.id)
    category = SqlCategoryRepository(engine).get(book.category_id) if book.category_id is not None else None
    if category:
        fans = [u for u in _without(_fans_of_category(engine, category["slug"]), actor_id) if u not in told]
        sent += SqlNotificationRepository.publish(engine, fans, "new_book", f"Sách mới thể loại {category['name']}", book.title, book.id)
    return sent


def announce_book_update(engine: Engine, book: Book, what: str, actor_id: int | None) -> int:
    """The description or the cover of a followed public book changed."""
    if not book.is_public:
        return 0
    followers = _without(SqlFollowRepository.followers(engine, "book", str(book.id)), actor_id)
    return SqlNotificationRepository.publish(engine, followers, "book_update", f"Cập nhật: {book.title}", what, book.id)


def announce_everyone(engine: Engine, title: str, body: str, actor_id: int | None, book_id: int | None = None) -> int:
    """A message from the administrators (maintenance, a new voice...) to every account."""
    with engine.connect() as conn:
        everyone = [int(r[0]) for r in conn.execute(text("SELECT id FROM users")).fetchall()]
    return SqlNotificationRepository.publish(engine, _without(everyone, actor_id), "system", title, body, book_id)


def celebrate_goal(engine: Engine, user_id: int) -> bool:
    """Once a day, when the reader has listened to their daily goal, put a congratulation on their bell."""
    goals = SqlGoalRepository(engine, user_id)
    goal = goals.goal_minutes()
    if goal <= 0:
        return False
    notifications = SqlNotificationRepository(engine, user_id)
    today = goals.daily_minutes(1)[-1]["minutes"]
    if today < goal or notifications.has_today("goal"):
        return False
    SqlNotificationRepository.publish(engine, [user_id], "goal", "Đạt mục tiêu hôm nay! 🎉", f"Bạn đã nghe {today:g} phút (mục tiêu {goal} phút).", None)
    return True
