"""The book detail page: the description someone wrote, who may change it, and what the reader sees of the book."""

from __future__ import annotations

import io

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text

from src.core.storage.migrations import run_migrations, upgrade_columns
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


def _upload(client: TestClient, title: str, **form: str) -> int:
    body = f"Chương 1\n\nMột câu văn của {title}. Câu thứ hai.\n\nChương 2\n\nCâu cuối cùng của chương hai."
    response = client.post("/api/books/ingest", files={"file": (f"{title}.txt", io.BytesIO(body.encode()))}, data={"title": title, **form})
    assert response.status_code == 201, response.text
    return response.json()["book_id"]


def test_the_description_written_at_upload_is_tidied_and_shown_on_the_detail(people) -> None:
    alice, *_ = people
    book = _upload(alice, "Có mô tả", description="  Dòng một   có khoảng trắng.\n\n\n\n\nĐoạn hai.  ")
    detail = alice.get(f"/api/books/{book}").json()
    assert detail["description"] == "Dòng một có khoảng trắng.\n\nĐoạn hai."  # trimmed, spaces collapsed, blank lines limited
    assert detail["estimated_minutes"] >= 1 and detail["is_mine"] and detail["on_shelf"] and detail["progress"] is None
    assert alice.get(f"/api/books/{_upload(alice, 'Không mô tả')}").json()["description"] == ""


def test_description_can_be_changed_and_cleared_by_those_who_may_edit_the_book(people) -> None:
    alice, admin, bob = people
    mine = _upload(alice, "Của Alice")
    assert alice.patch(f"/api/books/{mine}", json={"description": "Mô tả mới"}).json()["description"] == "Mô tả mới"
    assert alice.patch(f"/api/books/{mine}", json={"description": ""}).json()["description"] == ""  # "" clears
    assert alice.patch(f"/api/books/{mine}", json={}).status_code == 400
    assert alice.patch(f"/api/books/{mine}", json={"description": "x" * 5001}).status_code == 400
    assert bob.patch(f"/api/books/{mine}", json={"description": "hack"}).status_code == 404  # someone else's private book

    system = _upload(admin, "Sách hệ thống", is_public="true", description="Giới thiệu của admin")
    assert bob.get(f"/api/books/{system}").json()["description"] == "Giới thiệu của admin"  # everyone reads it
    assert bob.patch(f"/api/books/{system}", json={"description": "hack"}).status_code == 403  # only an admin changes it
    assert admin.patch(f"/api/books/{system}", json={"description": "Đã sửa"}).json()["description"] == "Đã sửa"
    big = admin.post("/api/books/ingest", files={"file": ("a.txt", io.BytesIO(b"Mot cau."))}, data={"description": "x" * 5001})
    assert big.status_code == 400  # too long is refused, not silently cut


def test_a_reader_sees_their_own_shelf_state_and_progress(people) -> None:
    alice, admin, bob = people
    system = _upload(admin, "Sách chung", is_public="true")
    before = alice.get(f"/api/books/{system}").json()
    assert before["on_shelf"] is False and before["progress"] is None and before["is_mine"] is False
    assert alice.post(f"/api/books/{system}/shelf").status_code == 204
    assert alice.post("/api/bookmarks", json={"book_id": system, "current_chapter": 2, "current_sentence_index": 2, "completion_percentage": 60}).status_code in (200, 201)
    after = alice.get(f"/api/books/{system}").json()
    assert after["on_shelf"] is True and after["progress"]["current_chapter"] == 2 and after["progress"]["completion_percentage"] == 60
    assert bob.get(f"/api/books/{system}").json()["progress"] is None  # progress is personal
    private = _upload(alice, "Riêng")
    assert bob.get(f"/api/books/{private}").status_code == 404 and admin.get(f"/api/books/{private}").status_code == 404


def test_the_detail_page_has_the_chapter_list(people) -> None:
    alice, *_ = people
    chapters = alice.get(f"/api/books/{_upload(alice, 'Hai chương')}/chapters").json()["chapters"]
    assert [c["title"] for c in chapters] == ["Chương 1", "Chương 2"] and chapters[1]["start_sentence_index"] > 0


def test_an_older_database_gets_the_description_column(test_engine: Engine) -> None:
    with test_engine.begin() as conn:
        conn.execute(text("ALTER TABLE books DROP COLUMN description"))
    assert "books.description" in upgrade_columns(test_engine)
    assert upgrade_columns(test_engine) == []  # and a second run adds nothing
    run_migrations(test_engine)  # a normal start-up keeps working
