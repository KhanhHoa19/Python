"""Following and the bell: who is told when a followed author publishes or a followed book gets a new chapter."""

from __future__ import annotations

import io

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine

from tests.auth_helpers import make_user, sign_in, user_by_name
from tests.integration.test_accounts import app  # noqa: F401  (fixture)
from tests.integration.test_api_extended import provider  # noqa: F401


@pytest.fixture
def people(app: TestClient, test_engine: Engine, provider):  # noqa: F811
    return (
        sign_in(TestClient(app.app), test_engine, make_user(test_engine, "alice")),
        sign_in(TestClient(app.app), test_engine, user_by_name(test_engine, "admin")),
        sign_in(TestClient(app.app), test_engine, make_user(test_engine, "bob")),
    )


def _publish(admin: TestClient, title: str, author: str = "Nam Cao", public: bool = True) -> int:
    body = f"Chương 1\n\nMột câu văn của {title}. Câu thứ hai."
    response = admin.post("/api/books/ingest", files={"file": (f"{title}.txt", io.BytesIO(body.encode()))},
                          data={"title": title, "author": author, "is_public": str(public).lower()})
    assert response.status_code == 201, response.text
    return response.json()["book_id"]


def _bell(client: TestClient) -> dict:
    return client.get("/api/notifications").json()


def _chapter(admin: TestClient, book: int, title: str = "Chương mới") -> int:
    response = admin.post(f"/api/books/{book}/chapters", files={"file": ("c.txt", io.BytesIO("Đây là chương thêm vào. Có hai câu.".encode()))},
                          data={"title": title})
    return response.status_code


def test_following_an_author_brings_new_books_to_the_bell_of_followers_only(people) -> None:
    alice, admin, bob = people
    first = _publish(admin, "Sách một")
    assert alice.put(f"/api/books/{first}/follow", json={"kind": "author", "following": True}).status_code == 204
    assert alice.get(f"/api/books/{first}").json()["following_author"] is True
    assert bob.get(f"/api/books/{first}").json()["following_author"] is False

    second = _publish(admin, "Sách hai")
    _publish(admin, "Sách của người khác", author="Tô Hoài")
    bell = _bell(alice)
    assert bell["unread"] == 1 and bell["items"][0]["kind"] == "new_book" and bell["items"][0]["book_id"] == second
    assert bell["items"][0]["title"] == "Sách mới của Nam Cao" and bell["items"][0]["body"] == "Sách hai"
    assert _bell(bob) == {"unread": 0, "items": []}


def test_a_new_chapter_reaches_followers_of_that_book_and_the_book_grows(people) -> None:
    alice, admin, bob = people
    book = _publish(admin, "Truyện dài")
    alice.put(f"/api/books/{book}/follow", json={"kind": "book", "following": True})
    assert _chapter(admin, book, "Chương hai") == 201
    chapters = alice.get(f"/api/books/{book}/chapters").json()["chapters"]
    assert [c["title"] for c in chapters][-1] == "Chương hai" and len(chapters) == 2
    assert alice.get(f"/api/books/{book}").json()["total_chapters"] == 2
    assert chapters[1]["start_sentence_index"] == chapters[0]["end_sentence_index"] + 1
    bell = _bell(alice)
    assert bell["unread"] == 1 and bell["items"][0]["kind"] == "new_chapter" and bell["items"][0]["body"] == "Chương hai"
    assert _bell(bob)["unread"] == 0


def test_reading_clears_the_red_number_and_nobody_reads_for_somebody_else(people) -> None:
    alice, admin, bob = people
    book = _publish(admin, "Đọc rồi")
    for who in (alice, bob):
        who.put(f"/api/books/{book}/follow", json={"kind": "book", "following": True})
    _chapter(admin, book)
    _chapter(admin, book, "Nữa")
    ids = [n["id"] for n in _bell(alice)["items"]]
    assert _bell(alice)["unread"] == 2
    assert bob.post("/api/notifications/read", json={"ids": ids}).status_code == 204  # Bob cannot touch Alice's
    assert _bell(alice)["unread"] == 2
    alice.post("/api/notifications/read", json={"ids": ids[:1]})
    assert _bell(alice)["unread"] == 1
    alice.post("/api/notifications/read", json={})
    assert _bell(alice)["unread"] == 0 and len(_bell(alice)["items"]) == 2
    assert _bell(bob)["unread"] == 2


def test_unfollowing_stops_the_news_and_the_one_who_publishes_is_not_told(people) -> None:
    alice, admin, _ = people
    book = _publish(admin, "Bỏ theo dõi")
    alice.put(f"/api/books/{book}/follow", json={"kind": "book", "following": True})
    admin.put(f"/api/books/{book}/follow", json={"kind": "book", "following": True})
    alice.put(f"/api/books/{book}/follow", json={"kind": "book", "following": False})
    _chapter(admin, book)
    assert _bell(alice)["unread"] == 0 and _bell(admin)["unread"] == 0


def test_rules_of_following_and_adding_chapters(people) -> None:
    alice, admin, bob = people
    private = alice.post("/api/books/ingest", files={"file": ("p.txt", io.BytesIO(b"Mot cau.  Hai cau."))}, data={"title": "Riêng"}).json()["book_id"]
    assert alice.put(f"/api/books/{private}/follow", json={"kind": "book", "following": True}).status_code == 400  # private
    assert bob.put(f"/api/books/{private}/follow", json={"kind": "book", "following": True}).status_code == 404  # not his to see
    public = _publish(admin, "Không rõ tác giả", author="Unknown")
    assert alice.put(f"/api/books/{public}/follow", json={"kind": "author", "following": True}).status_code == 400
    assert alice.put(f"/api/books/{public}/follow", json={"kind": "genre", "following": True}).status_code == 400
    assert _chapter(alice, public) == 403  # a member cannot extend the system's book
    assert _chapter(alice, private) == 201  # but can extend their own
    empty = alice.post(f"/api/books/{private}/chapters", files={"file": ("e.txt", io.BytesIO(b"   "))})
    assert empty.status_code == 400


def test_deleting_a_book_takes_its_follows_and_news_with_it(people) -> None:
    alice, admin, _ = people
    book = _publish(admin, "Sẽ bị xoá")
    alice.put(f"/api/books/{book}/follow", json={"kind": "book", "following": True})
    _chapter(admin, book)
    assert admin.delete(f"/api/books/{book}").status_code == 204
    assert _bell(alice) == {"unread": 0, "items": []}


def _fan(client: TestClient, slugs: str) -> None:
    assert client.put("/api/recommendations/preferences", json={"favorite_categories": slugs.split(","), "onboarded": True}).status_code == 200


def test_a_new_public_book_reaches_readers_who_like_its_category_once(people) -> None:
    alice, admin, bob = people
    _fan(alice, "trinh-tham")
    _fan(bob, "khoa-hoc")
    body = "Chương 1\n\nMột câu. Hai câu."
    send = lambda title, author: admin.post("/api/books/ingest", files={"file": (f"{title}.txt", io.BytesIO(f"{body} {title}".encode()))},  # noqa: E731
                                            data={"title": title, "author": author, "is_public": "true", "category_id": _category(admin, "Trinh thám")})
    first = _publish(admin, "Sách của Nam Cao")  # no category given: "Khác", nobody's favourite
    alice.put(f"/api/books/{first}/follow", json={"kind": "author", "following": True})
    assert send("Vụ án A", "Tác giả lạ").status_code == 201
    bell = _bell(alice)
    assert bell["unread"] == 1 and bell["items"][0]["title"] == "Sách mới thể loại Trinh thám" and bell["items"][0]["body"] == "Vụ án A"
    assert _bell(bob)["unread"] == 0
    assert send("Vụ án B", "Nam Cao").status_code == 201  # Alice follows the author AND likes the category: one bell, not two
    assert [n["title"] for n in _bell(alice)["items"][:2]] == ["Sách mới của Nam Cao", "Sách mới thể loại Trinh thám"]
    assert _bell(alice)["unread"] == 2


def _category(client: TestClient, name: str) -> str:
    return str(next(c["id"] for c in client.get("/api/categories").json() if c["name"] == name))


def test_publishing_a_private_book_announces_it_too(people, test_engine: Engine) -> None:
    alice, admin, _ = people
    _fan(alice, "khac")
    private = admin.post("/api/books/ingest", files={"file": ("p.txt", io.BytesIO("Một câu. Hai câu.".encode()))}, data={"title": "Nháp"}).json()["book_id"]
    assert _bell(alice)["unread"] == 0
    admin.put(f"/api/admin/books/{private}/public", json={"is_public": True})
    assert _bell(alice)["items"][0]["body"] == "Nháp"
    admin.put(f"/api/admin/books/{private}/public", json={"is_public": True})  # already public: no second announcement
    assert _bell(alice)["unread"] == 1


def test_changed_description_or_cover_reaches_followers_of_the_book(people) -> None:
    alice, admin, bob = people
    book = _publish(admin, "Có cập nhật")
    alice.put(f"/api/books/{book}/follow", json={"kind": "book", "following": True})
    admin.patch(f"/api/books/{book}", json={"description": "Mô tả đầu tiên"})
    admin.patch(f"/api/books/{book}", json={"description": "Mô tả đầu tiên"})  # unchanged: silent
    admin.patch(f"/api/books/{book}", json={"title": "Có cập nhật!"})  # a title change is not news
    png = io.BytesIO()
    from PIL import Image

    Image.new("RGB", (300, 400), "red").save(png, "PNG")
    assert admin.put(f"/api/books/{book}/cover", files={"file": ("c.png", png.getvalue(), "image/png")}).status_code == 200
    bell = _bell(alice)
    assert [(n["kind"], n["body"]) for n in bell["items"]] == [("book_update", "Ảnh bìa mới"), ("book_update", "Mô tả mới")]
    assert bell["items"][0]["title"] == "Cập nhật: Có cập nhật!"  # the title as it is now
    assert _bell(bob)["unread"] == 0


def test_a_book_left_half_listened_gets_one_nudge_per_pause(people, test_engine: Engine) -> None:
    from sqlalchemy import text

    alice, admin, _ = people
    book = _publish(admin, "Bỏ dở")
    alice.post(f"/api/books/{book}/shelf")
    with test_engine.begin() as conn:  # listening happened 5 days ago and stopped halfway
        conn.execute(text("UPDATE user_book_progress SET status = 'reading', last_read_at = '2020-01-01 00:00:00' WHERE book_id = :b"), {"b": book})
    bell = _bell(alice)
    assert bell["unread"] == 1 and bell["items"][0]["kind"] == "resume" and "Bỏ dở" in bell["items"][0]["body"] and bell["items"][0]["book_id"] == book
    assert _bell(alice)["unread"] == 1  # asking again does not nag again
    with test_engine.begin() as conn:  # a fresh listen resets the clock: no nudge yet
        conn.execute(text("UPDATE user_book_progress SET last_read_at = CURRENT_TIMESTAMP WHERE book_id = :b"), {"b": book})
    assert _bell(alice)["unread"] == 1


def test_admin_announcements_and_new_voices_reach_everybody_else(people) -> None:
    alice, admin, bob = people
    assert alice.post("/api/admin/announcements", json={"title": "x"}).status_code == 403
    assert admin.post("/api/admin/announcements", json={"title": "  Bảo trì   tối nay ", "body": "22:00 – 23:00"}).json() == {"sent": _others_count(admin)}
    for who in (alice, bob):
        item = _bell(who)["items"][0]
        assert (item["kind"], item["title"], item["body"], item["book_id"]) == ("system", "Bảo trì tối nay", "22:00 – 23:00", None)
    assert _bell(admin)["unread"] == 0
    assert admin.post("/api/admin/announcements", json={"title": ""}).status_code == 400


def _others_count(admin: TestClient) -> int:
    """How many accounts exist besides the admin (the test fixture creates a tester too)."""
    return len(admin.get("/api/admin/users").json()["users"])
