"""Search inside a book, daily goals, reviews, collections and the admin audit log."""

from __future__ import annotations

import io

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text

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


def _upload(client: TestClient, title: str, public: bool = False, body: str | None = None) -> int:
    body = body or f"Chương 1\n\nCon mèo ngồi trên mái nhà. Trời đã tối của {title}.\n\nChương 2\n\nĐêm khuya, con MÈO kêu rất to. Mọi người đều ngủ."
    response = client.post("/api/books/ingest", files={"file": (f"{title}.txt", io.BytesIO(body.encode()))},
                           data={"title": title, "author": "Nam Cao", "is_public": str(public).lower()})
    assert response.status_code == 201, response.text
    return response.json()["book_id"]


def _listen(engine: Engine, user_id: int, book: int, seconds: int, day: str = "CURRENT_TIMESTAMP") -> None:
    start = day if day == "CURRENT_TIMESTAMP" else f"'{day}'"
    with engine.begin() as conn:
        conn.execute(text(f"INSERT INTO reading_sessions (book_id, user_id, start_time, end_time, duration_seconds, sentences_read, words_read) "  # noqa: S608
                          f"VALUES (:b, :u, {start}, {start}, :s, 5, 50)"), {"b": book, "u": user_id, "s": seconds})


# ------------------------------------------------------------------------------------------------ search

def test_search_finds_sentences_ignoring_accents_and_case_with_their_chapter(people) -> None:
    alice, _, bob = people
    book = _upload(alice, "Tìm kiếm")
    found = alice.get(f"/api/books/{book}/search", params={"q": "con meo"}).json()
    assert [(h["chapter_index"], h["chapter_title"]) for h in found["hits"]] == [(1, "Chương 1"), (2, "Chương 2")]
    assert found["hits"][1]["text"].startswith("Đêm khuya") and found["has_more"] is False
    assert [h["sentence_index"] for h in found["hits"]] == sorted(h["sentence_index"] for h in found["hits"])
    assert alice.get(f"/api/books/{book}/search", params={"q": "con meo", "limit": 1}).json()["has_more"] is True
    assert alice.get(f"/api/books/{book}/search", params={"q": "không có từ này"}).json()["hits"] == []
    assert alice.get(f"/api/books/{book}/search", params={"q": "a"}).status_code == 400
    assert bob.get(f"/api/books/{book}/search", params={"q": "con meo"}).status_code == 404  # somebody else's private book


# -------------------------------------------------------------------------------------------------- goals

def test_goal_streak_badges_and_one_congratulation_a_day(people, test_engine: Engine) -> None:
    alice, admin, _ = people
    alice_id = user_by_name(test_engine, "alice").id
    book = _upload(alice, "Mục tiêu")
    start = alice.get("/api/goals").json()
    assert (start["goal_minutes"], start["streak"], start["completed_books"]) == (0, 0, 0) and not any(b["earned"] for b in start["badges"])
    assert alice.put("/api/goals", json={"goal_minutes": 601}).status_code == 400
    assert alice.put("/api/goals", json={"goal_minutes": 10}).json()["goal_minutes"] == 10
    _listen(test_engine, alice_id, book, 300)
    mid = alice.get("/api/goals").json()
    assert (mid["today_minutes"], mid["goal_reached"], mid["streak"]) == (5.0, False, 1)
    assert [n for n in alice.get("/api/notifications").json()["items"] if n["kind"] == "goal"] == []
    _listen(test_engine, alice_id, book, 400)
    done = alice.get("/api/goals").json()
    assert done["goal_reached"] and {b["id"] for b in done["badges"] if b["earned"]} == {"first"}
    for _ in range(2):  # asking twice congratulates once
        goal_news = [n for n in alice.get("/api/notifications").json()["items"] if n["kind"] == "goal"]
    assert len(goal_news) == 1 and "mục tiêu" in goal_news[0]["title"]
    assert alice.put("/api/goals", json={"goal_minutes": 0}).json()["goal_reached"] is False


# ------------------------------------------------------------------------------------------------ reviews

def test_reviews_average_replace_and_moderation(people) -> None:
    alice, admin, bob = people
    book = _upload(admin, "Được chấm", public=True)
    assert alice.put(f"/api/books/{book}/review", json={"rating": 5, "comment": "  Rất   hay\n\n\n"}).status_code == 204
    assert bob.put(f"/api/books/{book}/review", json={"rating": 2}).status_code == 204
    assert alice.put(f"/api/books/{book}/review", json={"rating": 4, "comment": "Nghĩ lại thì 4 sao"}).status_code == 204  # replaces
    reviews = alice.get(f"/api/books/{book}/reviews").json()
    assert (reviews["average"], reviews["count"]) == (3.0, 2) and reviews["mine"]["comment"] == "Nghĩ lại thì 4 sao"
    assert {r["is_mine"] for r in reviews["items"]} == {True, False}
    detail = alice.get(f"/api/books/{book}").json()
    assert (detail["rating_average"], detail["rating_count"]) == (3.0, 2)
    explored = next(b for b in alice.get("/api/books/explore").json() if b["id"] == book)
    assert (explored["rating_average"], explored["rating_count"]) == (3.0, 2)
    assert alice.put(f"/api/books/{book}/review", json={"rating": 6}).status_code == 400
    assert admin.put(f"/api/books/{book}/review", json={"rating": 5}).status_code == 403  # administrators do not rate
    assert bob.delete(f"/api/books/{book}/reviews/1").status_code == 403
    alice_id = alice.get(f"/api/books/{book}/reviews").json()["mine"]["user_id"]
    assert admin.delete(f"/api/books/{book}/reviews/{alice_id}").status_code == 204  # moderation
    assert alice.get(f"/api/books/{book}/reviews").json()["mine"] is None
    assert bob.delete(f"/api/books/{book}/review").status_code == 204
    assert bob.get(f"/api/books/{book}/reviews").json() == {"average": None, "count": 0, "mine": None, "items": []}
    private = _upload(alice, "Riêng")
    assert bob.put(f"/api/books/{private}/review", json={"rating": 3}).status_code == 404


# ---------------------------------------------------------------------------------------------- collections

def test_collections_private_public_and_what_each_reader_may_put_in(people) -> None:
    alice, admin, bob = people
    public = _upload(admin, "Sách công khai", public=True)
    mine = _upload(alice, "Sách riêng của Alice")
    created = alice.post("/api/collections", json={"name": "  Mùa  hè ", "description": "Đọc dần"})
    assert created.status_code == 201 and created.json()["name"] == "Mùa hè" and created.json()["is_mine"] and not created.json()["is_public"]
    cid = created.json()["id"]
    assert alice.post("/api/collections", json={"name": "x", "is_public": True}).status_code == 403  # only an administrator publishes
    for book in (public, mine):
        assert alice.put(f"/api/collections/{cid}/books/{book}").status_code == 204
    assert alice.put(f"/api/collections/{cid}/books/{public}").status_code == 204  # twice: still once
    detail = alice.get(f"/api/collections/{cid}").json()
    assert [b["title"] for b in detail["books"]] == ["Sách công khai", "Sách riêng của Alice"] and detail["book_count"] == 2
    flags = {c["id"]: c["has_book"] for c in alice.get("/api/collections", params={"book_id": mine}).json()}
    assert flags[cid] is True
    assert bob.get(f"/api/collections/{cid}").status_code == 404 and cid not in {c["id"] for c in bob.get("/api/collections").json()}
    assert bob.put(f"/api/collections/{cid}/books/{public}").status_code == 404
    assert alice.put(f"/api/collections/{cid}/books/{_upload(bob, 'Của Bob')}").status_code == 404  # not hers to see

    featured = admin.post("/api/collections", json={"name": "Trinh thám mùa hè", "description": "Chọn lọc"})
    assert featured.json()["is_public"] is True  # an administrator has no private lists
    fid = featured.json()["id"]
    assert admin.put(f"/api/collections/{fid}/books/{public}").status_code == 204
    assert admin.put(f"/api/collections/{fid}/books/{_upload(admin, 'Nháp của admin')}").status_code == 400  # public takes public only
    assert bob.get(f"/api/collections/{fid}").json()["books"][0]["title"] == "Sách công khai"
    assert bob.put(f"/api/collections/{fid}/books/{public}").status_code == 403 and bob.delete(f"/api/collections/{fid}").status_code == 403
    assert alice.patch(f"/api/collections/{cid}", json={"name": "Mùa đông"}).json()["name"] == "Mùa đông"
    assert alice.patch(f"/api/collections/{cid}", json={}).status_code == 400
    assert alice.delete(f"/api/collections/{cid}/books/{public}").status_code == 204
    assert [b["title"] for b in alice.get(f"/api/collections/{cid}").json()["books"]] == ["Sách riêng của Alice"]
    assert alice.delete(f"/api/collections/{cid}").status_code == 204 and alice.get(f"/api/collections/{cid}").status_code == 404
    assert admin.delete(f"/api/collections/{fid}").status_code == 204


def test_a_book_made_private_again_drops_out_of_a_public_collection(people) -> None:
    alice, admin, _ = people
    book = _upload(admin, "Rút lại", public=True)
    fid = admin.post("/api/collections", json={"name": "Nổi bật"}).json()["id"]
    admin.put(f"/api/collections/{fid}/books/{book}")
    admin.put(f"/api/admin/books/{book}/public", json={"is_public": False})
    assert alice.get(f"/api/collections/{fid}").json()["books"] == []
    assert next(c for c in alice.get("/api/collections").json() if c["id"] == fid)["book_count"] == 0


# ---------------------------------------------------------------------------------------------------- audit

def test_admin_actions_are_logged_and_members_actions_are_not(people) -> None:
    alice, admin, _ = people
    book = _upload(admin, "Ghi nhật ký", public=True)
    admin.post("/api/admin/categories", json={"name": "Mới toanh", "icon": "book", "color": "#112233"})
    admin.post("/api/admin/announcements", json={"title": "Bảo trì"})
    _upload(alice, "Sách của Alice")
    alice.put(f"/api/books/{book}/review", json={"rating": 5})
    log = admin.get("/api/admin/audit").json()
    assert [(e["action"], e["target"]) for e in log] == [
        ("Gửi thông báo hệ thống", "Bảo trì"), ("Thêm thể loại", "Mới toanh"), ("Đăng sách hệ thống", "Ghi nhật ký")]
    assert all(e["admin_name"] and e["created_at"] for e in log)
    assert alice.get("/api/admin/audit").status_code == 403
    assert admin.delete(f"/api/books/{book}").status_code == 204
    assert admin.get("/api/admin/audit").json()[0] == {**admin.get("/api/admin/audit").json()[0], "action": "Xóa sách", "target": "Ghi nhật ký"}
